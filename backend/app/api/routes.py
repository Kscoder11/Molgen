import importlib.util

from app.models import (
    Checkpoint,
    Dock,
    Experiment,
    Job,
    Metric,
    Molecule,
    Pocket,
    Project,
    Properties,
    Protein,
    Ranking,
    RewardEvaluation,
    Session,
    Trajectory,
)
from app.schemas import (
    Control,
    Diagnostic,
    Docking,
    Generation,
    Manual,
    Policy,
    Predict,
    ProjectIn,
    Rank,
    Train,
)
from app.services.proteins import ingest, manual_pocket, parse, residues
from app.settings import (
    CHECKPOINT,
    DIFF_PY,
    DIFF_REPO,
    JAVA,
    P2RANK,
    REFERENCE,
    REFERENCE_HASH,
    VINA,
    protein_path,
)
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, Response
from scipy.spatial import cKDTree
from sqlalchemy import select, update

router = APIRouter(prefix="/api/v1")


def session():
    with Session.begin() as db:
        yield db


DB = Depends(session)


def get(db, kind, id):
    row = db.get(kind, id)
    if row is None:
        raise HTTPException(404, kind.__name__ + " does not exist")
    return row


def project_for(db, pocket):
    return get(db, Protein, pocket.protein_id).project_id


def enqueue(db, project, kind, config):
    row = Job(project_id=project, kind=kind, config=config)
    db.add(row)
    db.flush()
    return row.public()


def available():
    return {
        "BioPython / RDKit": "available",
        "P2Rank": "available"
        if P2RANK and (not P2RANK.endswith(".bat") or JAVA)
        else "unconfigured",
        "DiffSBDD": "configured"
        if DIFF_PY
        and CHECKPOINT.is_file()
        and (DIFF_REPO / "generate_ligands.py").is_file()
        else "unconfigured",
        "AutoDock Vina": "available"
        if VINA and importlib.util.find_spec("meeko")
        else "unconfigured",
        "PolicyForge": "checkpoint required",
    }


@router.post("/projects", status_code=201)
def new_project(body: ProjectIn, db=DB):
    row = Project(name=body.name, owner_id=1)
    db.add(row)
    db.flush()
    return row.public()


@router.get("/reference")
def reference():
    return FileResponse(REFERENCE, media_type="chemical/x-pdb")


@router.post("/demo")
def demo(db=DB):
    old = db.scalar(
        select(Project)
        .join(Protein)
        .where(
            Project.name == "Lysozyme reference study", Protein.sha256 == REFERENCE_HASH
        )
        .limit(1)
    )
    if old:
        return old.public()
    project = Project(name="Lysozyme reference study", owner_id=1)
    db.add(project)
    db.flush()
    protein = ingest(db, project.id, REFERENCE.read_bytes(), REFERENCE.name)
    model = parse(REFERENCE.read_bytes(), "pdb")
    tree = cKDTree(
        [
            a.coord
            for r in model.get_residues()
            if r.resname == "NAG"
            for a in r
            if a.element != "H"
        ]
    )
    keys = [
        k
        for k, r in residues(model).items()
        if min(tree.query([a.coord for a in r])[0]) < 6.0
    ]
    pocket = manual_pocket(db, protein, keys)
    pocket.method = "co-crystal"
    pocket.details = {
        "ligand": "NAG",
        "selection_radius_A": 6.0,
        "center_method": "selected heavy atom centroid",
    }
    return project.public()


@router.post("/proteins/upload", status_code=201)
def upload(project_id: int = Form(...), file: UploadFile = File(...), db=DB):
    get(db, Project, project_id)
    return ingest(
        db, project_id, file.file.read(12_000_001), file.filename or ""
    ).public()


@router.get("/proteins/{id}/structure")
def structure(id: int, db=DB):
    row = get(db, Protein, id)
    return FileResponse(protein_path(row), media_type="text/plain")


@router.post("/pockets/manual", status_code=201)
def manual(body: Manual, db=DB):
    return manual_pocket(db, get(db, Protein, body.protein_id), body.residues).public()


@router.post("/pockets/predict", status_code=202)
def predict(body: Predict, db=DB):
    p = get(db, Protein, body.protein_id)
    if body.chain is not None and body.chain not in p.summary["chains"]:
        raise HTTPException(422, "Unknown chain")
    return enqueue(db, p.project_id, "pocket prediction", body.model_dump())


@router.post("/generation/run", status_code=202)
def generate(body: Generation, db=DB):
    p = get(db, Pocket, body.pocket_id)
    protein = get(db, Protein, p.protein_id)
    if protein.sha256 != REFERENCE_HASH:
        raise HTTPException(422, "Generation supports the bundled 1HEW benchmark")
    return enqueue(db, protein.project_id, "generation", body.model_dump())


@router.post("/molecules/control", status_code=202)
def control(body: Control, db=DB):
    return enqueue(
        db,
        project_for(db, get(db, Pocket, body.pocket_id)),
        "control import",
        body.model_dump(),
    )


@router.post("/docking/run", status_code=202)
def docking(body: Docking, db=DB):
    mol = get(db, Molecule, body.molecule_id)
    return enqueue(
        db,
        project_for(db, get(db, Pocket, mol.pocket_id)),
        "docking",
        body.model_dump(),
    )


@router.post("/ranking/run", status_code=202)
def ranking(body: Rank, db=DB):
    get(db, Project, body.project_id)
    return enqueue(db, body.project_id, "ranking", body.model_dump())


@router.get("/molecules/{id}")
def molecule(id: int, db=DB):
    mol = get(db, Molecule, id)
    return {
        **mol.summary(),
        "properties": db.scalar(
            select(Properties).where(Properties.molecule_id == id)
        ).values,
        "docking_ids": list(db.scalars(select(Dock.id).where(Dock.molecule_id == id))),
        "ranking_ids": list(
            db.scalars(select(Ranking.id).where(Ranking.molecule_id == id))
        ),
    }


@router.get("/molecules/{id}/sdf")
def sdf(id: int, db=DB):
    return PlainTextResponse(
        get(db, Molecule, id).sdf + "$$$$\n",
        media_type="chemical/x-mdl-sdfile",
        headers={"Content-Disposition": f"attachment; filename=molecule-{id}.sdf"},
    )


@router.get("/molecules/{id}/smiles")
def smiles(id: int, db=DB):
    return PlainTextResponse(
        get(db, Molecule, id).smiles + "\n",
        headers={"Content-Disposition": f"attachment; filename=molecule-{id}.smi"},
    )


@router.get("/docking/{id}/pose")
def pose(id: int, db=DB):
    return PlainTextResponse(
        get(db, Dock, id).pose,
        media_type="chemical/x-mdl-sdfile",
        headers={"Content-Disposition": f"attachment; filename=pose-{id}.sdf"},
    )


@router.get("/jobs/{id}")
def job(id: int, db=DB):
    return get(db, Job, id).public()


@router.post("/jobs/{id}/cancel")
def cancel(id: int, db=DB):
    get(db, Job, id)
    updated = db.execute(
        update(Job)
        .where(Job.id == id, Job.status.in_(["queued", "running"]))
        .values(
            status="cancelled",
            log="Cancellation requested. Any in-flight output is discarded.",
        )
    )
    if not updated.rowcount:
        raise HTTPException(409, "Job has already reached a terminal state")
    return get(db, Job, id).public()


@router.post("/policy/experiments", status_code=201)
def experiment(body: Policy, db=DB):
    get(db, Project, body.project_id)

    def hashes(ids):
        proteins = [get(db, Protein, get(db, Pocket, id).protein_id) for id in ids]
        if any(p.project_id != body.project_id for p in proteins):
            raise HTTPException(422, "Pocket belongs to a different project")
        return {p.sha256 for p in proteins}

    if hashes(body.pocket_ids) & hashes(body.held_out_ids):
        raise HTTPException(
            422, "Training and held-out sets overlap at the structure level"
        )
    row = Experiment(
        project_id=body.project_id,
        name=body.name,
        config={
            **body.model_dump(),
            "reward": {"synthesis": 0.45, "affinity": 0.35, "validity": 0.20},
        },
        status="awaiting compatible checkpoint",
    )
    db.add(row)
    db.flush()
    return row.public()


@router.get("/policy/experiments/{id}")
def experiment_detail(id: int, db=DB):
    return get(db, Experiment, id).public()


@router.post("/policy/train")
def train(body: Train, db=DB):
    get(db, Experiment, body.experiment_id)
    raise HTTPException(
        409,
        "No pretrained fixed-pocket categorical policy with verified stochastic transition densities is installed.",
    )


@router.post("/policy/diagnostics", status_code=202)
def numerical_control(body: Diagnostic, db=DB):
    get(db, Project, body.project_id)
    return enqueue(db, body.project_id, "optimizer diagnostic", body.model_dump())


@router.post("/molecules/{id}/accessibility", status_code=202)
def accessibility(id: int, db=DB):
    mol = get(db, Molecule, id)
    protein = get(db, Protein, get(db, Pocket, mol.pocket_id).protein_id)
    if protein.sha256 != REFERENCE_HASH:
        raise HTTPException(
            422, "Reward evaluation supports the 1HEW reference benchmark"
        )
    return enqueue(db, protein.project_id, "reward evaluation", {"molecule_id": id})


@router.get("/policy/diagnostics/{id}")
def numerical_report(id: int, db=DB):
    job = get(db, Job, id)
    if job.kind != "optimizer diagnostic":
        raise HTTPException(404, "Numerical diagnostic not found")
    entries = lambda entity: [
        r.public()
        for r in db.scalars(
            select(entity).where(entity.job_id == id).order_by(entity.id)
        )
    ]
    return {
        "job": job.public(),
        "trajectories": entries(Trajectory),
        "rewards": entries(RewardEvaluation),
        "metrics": entries(Metric),
    }


@router.get("/policy/checkpoints/{id}")
def checkpoint_file(id: int, db=DB):
    item = get(db, Checkpoint, id)
    return Response(
        item.data,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename=numerical-checkpoint-{id}.pt",
            "ETag": f'"{item.sha256}"',
        },
    )


def report(db, id):
    rows = lambda query: list(db.scalars(query))
    items = lambda query: [r.public() for r in rows(query)]
    proteins = select(Protein).where(Protein.project_id == id)
    pocket_query = select(Pocket).join(Protein).where(Protein.project_id == id)
    mol_query = (
        select(Molecule).join(Pocket).join(Protein).where(Protein.project_id == id)
    )
    molecules = rows(mol_query)
    props = {
        p.molecule_id: p.values
        for p in rows(
            select(Properties).where(
                Properties.molecule_id.in_([m.id for m in molecules])
            )
        )
    }
    jobs = items(select(Job).where(Job.project_id == id).order_by(Job.id.desc()))
    docks = rows(
        select(Dock).join(Job).where(Job.project_id == id).order_by(Dock.id.desc())
    )
    return {
        "proteins": items(proteins),
        "pockets": items(pocket_query),
        "molecules": [{**m.summary(), "properties": props[m.id]} for m in molecules],
        "jobs": jobs,
        "docks": [{k: v for k, v in d.public().items() if k != "pose"} for d in docks],
        "rankings": items(
            select(Ranking)
            .join(Job)
            .where(Job.project_id == id)
            .order_by(Ranking.score.desc().nullslast(), Ranking.molecule_id)
        ),
        "experiments": items(select(Experiment).where(Experiment.project_id == id)),
    }


@router.get("/projects/{id}/report")
def project_report(id: int, db=DB):
    return {
        "project": get(db, Project, id).public(),
        "schema_version": 1,
        **report(db, id),
    }


@router.get("/workspace")
def workspace(project_id: int = 0, db=DB):
    projects = [r.public() for r in db.scalars(select(Project).order_by(Project.id))]
    if project_id:
        get(db, Project, project_id)
    state = report(db, project_id or (projects[0]["id"] if projects else 0))
    last = next(
        (
            j["id"]
            for j in state["jobs"]
            if j["kind"] == "ranking" and j["status"] == "completed"
        ),
        None,
    )
    state["rankings"] = [r for r in state["rankings"] if r["job_id"] == last]
    return {
        **state,
        "projects": projects,
        "engines": available(),
        "checkpoint": None,
        "counts": {
            "generated": sum(
                m["provenance"]["source"] == "DiffSBDD" for m in state["molecules"]
            ),
            "docking": sum(j["kind"] == "docking" for j in state["jobs"]),
            "validated": len(
                {
                    d["molecule_id"]
                    for d in state["docks"]
                    if d["validation"].get("passed") is True
                }
            ),
        },
    }
