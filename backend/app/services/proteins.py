import hashlib
import io
from pathlib import Path

import numpy as np
from app.models import Pocket, Protein
from app.settings import DATA, protein_path
from Bio.PDB import PDBIO, MMCIFParser, PDBParser, Select, is_aa


def parse(content, fmt):
    source = io.StringIO(content.decode("utf-8-sig"))
    parser = (
        PDBParser(PERMISSIVE=False, QUIET=True)
        if fmt == "pdb"
        else MMCIFParser(QUIET=True)
    )
    try:
        model = next(parser.get_structure("structure", source).get_models())
    except Exception as exc:
        raise ValueError("Could not parse the first coordinate model") from exc
    return model


def residues(model):
    return {
        f"{c.id.strip()}:{r.id[1]}{r.id[2].strip()}": r
        for c in model
        for r in c
        if is_aa(r, standard=True) and r.id[0] == " "
    }


def ingest(db, project_id, content, name):
    fmt = Path(name).suffix.lower().strip(".")
    if fmt == "mmcif":
        fmt = "cif"
    if fmt not in {"pdb", "cif"}:
        raise ValueError("Expected a PDB or mmCIF file")
    if not content or len(content) > 12_000_000:
        raise ValueError("Structure must be between 1 byte and 12 MB")
    model = parse(content, fmt)
    selection = residues(model)
    if not selection:
        raise ValueError("No standard amino acid residues in the first model")
    if not all(np.isfinite(a.coord).all() for a in model.get_atoms()):
        raise ValueError("Non-finite coordinates")
    key = hashlib.sha256(content).hexdigest()
    chains = {
        c.id.strip(): [k for k, r in selection.items() if r.parent is c] for c in model
    }
    item = Protein(
        project_id=project_id,
        name=Path(name).name[:160],
        sha256=key,
        format=fmt,
        summary={
            "chains": {k: v for k, v in chains.items() if v},
            "atoms": sum(1 for _ in model.get_atoms()),
            "residues": len(selection),
        },
    )
    path = protein_path(item)
    if not path.exists():
        from tempfile import NamedTemporaryFile

        with NamedTemporaryFile(dir=DATA, delete=False) as tmp:
            tmp.write(content)
        Path(tmp.name).replace(path)
    db.add(item)
    db.flush()
    return item


def manual_pocket(db, protein, keys):
    keys = list(dict.fromkeys(keys))
    available = residues(parse(protein_path(protein).read_bytes(), protein.format))
    if not keys or any(k not in available for k in keys):
        raise ValueError("Choose residues present in the selected structure")
    coords = [a.coord for key in keys for a in available[key] if a.element != "H"]
    if not coords:
        raise ValueError("Pocket has no heavy atoms")
    row = Pocket(
        protein_id=protein.id,
        method="manual",
        residues=keys,
        center=np.mean(coords, axis=0, dtype=np.float64).tolist(),
        details={"center_method": "heavy atom centroid"},
    )
    db.add(row)
    db.flush()
    return row


def receptor(protein, out, chain=None):
    model = parse(protein_path(protein).read_bytes(), protein.format)

    class Filter(Select):
        def accept_chain(self, c):
            return chain is None or c.id.strip() == chain

        def accept_residue(self, r):
            return r.id[0] == " " and is_aa(r, standard=True)

        def accept_atom(self, a):
            return not a.is_disordered() or a.get_altloc() in ("A", " ")

    writer = PDBIO()
    writer.set_structure(model)
    writer.save(str(out), Filter())
