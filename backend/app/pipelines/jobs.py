from pathlib import Path
from tempfile import TemporaryDirectory

from app.engines.docking.vina import dock
from app.engines.molecular_generation.diffsbdd import generate
from app.engines.pocket_detection.p2rank import predict
from app.engines.ranking.score import rank
from app.engines.validation.chemistry import conformer, descriptors, diversity, valid_3d
from app.models import Dock, Molecule, Pocket, Properties, Protein, Ranking
from rdkit import Chem
from sqlalchemy import select


def execute(db, job):
    cfg = job.config
    with TemporaryDirectory(prefix="molgen-") as temp:
        folder = Path(temp)
        if job.kind == "reward evaluation":
            from app.engines.validation.accessibility import evaluate
            from app.models import RewardEvaluation

            mol = db.get(Molecule, cfg["molecule_id"])
            latest = db.scalar(
                select(Dock)
                .where(Dock.molecule_id == mol.id)
                .order_by(Dock.id.desc())
                .limit(1)
            )
            result = evaluate(mol, latest, folder)
            db.add(RewardEvaluation(job_id=job.id, values=result))
            return result
        if job.kind == "optimizer diagnostic":
            from app.services.diagnostics import diagnostic

            return diagnostic(db, job, folder)
        if job.kind == "pocket prediction":
            return predict(db, db.get(Protein, cfg["protein_id"]), cfg["chain"], folder)
        if job.kind in ("generation", "control import"):
            pocket = db.get(Pocket, cfg["pocket_id"])
            protein = db.get(Protein, pocket.protein_id)
            if job.kind == "generation":
                samples, provenance = generate(protein, pocket, cfg, folder)
            else:
                samples = [conformer(cfg["smiles"], cfg["seed"])]
                provenance = {"source": "ETKDG control"}
            ids = []
            log = provenance.pop("engine_log", "")
            for i, mol in enumerate(samples, 1):
                if not valid_3d(mol):
                    continue
                smiles = Chem.MolToSmiles(Chem.RemoveHs(mol))
                row = Molecule(
                    name=cfg.get("name", f"MG-{job.id:04d}-{i:02d}"),
                    smiles=smiles,
                    sdf=Chem.MolToMolBlock(mol),
                    job_id=job.id,
                    pocket_id=pocket.id,
                    provenance={
                        **provenance,
                        "protein_sha256": protein.sha256,
                        "seed": cfg["seed"],
                        "config": cfg,
                    },
                )
                db.add(row)
                db.flush()
                db.add(Properties(molecule_id=row.id, values=descriptors(mol)))
                ids.append(row.id)
            if not ids:
                raise ValueError("No sanitized connected 3D molecules returned. " + log)
            return {
                "molecule_ids": ids,
                "requested": cfg.get("count", 1),
                "accepted": len(ids),
                "engine_log": log,
            }
        if job.kind == "docking":
            mol = db.get(Molecule, cfg["molecule_id"])
            pocket = db.get(Pocket, mol.pocket_id)
            score, pose, validation, log = dock(
                db.get(Protein, pocket.protein_id), pocket, mol, cfg, folder
            )
            item = Dock(
                molecule_id=mol.id,
                job_id=job.id,
                score=score,
                pose=pose,
                validation=validation,
            )
            db.add(item)
            db.flush()
            return {"dock_id": item.id, "vina_kcal_mol": score, "engine_log": log}
        if job.kind == "ranking":
            molecules = list(
                db.scalars(
                    select(Molecule)
                    .join(Pocket)
                    .join(Protein)
                    .where(Protein.project_id == job.project_id)
                )
            )
            for mol in molecules:
                latest = db.scalar(
                    select(Dock)
                    .where(Dock.molecule_id == mol.id)
                    .order_by(Dock.id.desc())
                    .limit(1)
                )
                props = db.scalar(
                    select(Properties).where(Properties.molecule_id == mol.id)
                )
                score, parts = rank(props.values, latest, cfg["weights"])
                db.add(
                    Ranking(
                        job_id=job.id,
                        molecule_id=mol.id,
                        dock_id=latest.id if latest else None,
                        score=score,
                        components=parts,
                    )
                )
            return {
                "candidate_count": len(molecules),
                "internal_diversity": diversity([m.smiles for m in molecules]),
            }
        raise ValueError("Unknown job kind")
