import hashlib
import os
import re
import subprocess

from app.services.process import run
from app.services.proteins import receptor
from app.settings import CHECKPOINT, DIFF_PY, DIFF_REPO, REFERENCE_HASH, ROOT
from rdkit import Chem

WEIGHT_HASH = "07f86764bf569aafbc40a9c15fc02de8e2550437dd0f17f657eab3abe66c372c"


def generate(protein, pocket, cfg, folder):
    if protein.sha256 != REFERENCE_HASH:
        raise ValueError(
            "Pretrained generation is enabled for the bundled 1HEW reference benchmark"
        )
    origin = os.getenv("MOLGEN_REMOTE_ORIGIN")
    if origin and cfg.get("execution", "configured") == "configured":
        from app.engines.molecular_generation.remote import remote_generation

        return remote_generation(origin, pocket, cfg)
    if (
        not DIFF_PY
        or not CHECKPOINT.is_file()
        or not (DIFF_REPO / "generate_ligands.py").exists()
    ):
        raise RuntimeError("DiffSBDD worker environment or checkpoint unavailable")
    if hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest() != WEIGHT_HASH:
        raise ValueError("Unexpected conditional checkpoint SHA-256")
    if any(not re.fullmatch(r"[^:]:-?\d+", key) for key in pocket.residues):
        raise ValueError("This checkpoint interface requires numeric residue IDs")
    path = folder / "receptor.pdb"
    receptor(protein, path)
    output = folder / "ligands.sdf"
    log = run(
        [
            DIFF_PY,
            ROOT / "scripts/sample_diffsbdd.py",
            DIFF_REPO,
            CHECKPOINT,
            path,
            output,
            cfg["seed"],
            cfg["count"],
            *pocket.residues,
        ],
        folder,
        3600,
    )
    git = subprocess.run(
        ["git", "-C", str(DIFF_REPO), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    return list(Chem.SDMolSupplier(str(output), removeHs=False)), {
        "source": "DiffSBDD",
        "checkpoint_sha256": WEIGHT_HASH,
        "upstream_revision": git.stdout.strip(),
        "engine_log": log,
    }
