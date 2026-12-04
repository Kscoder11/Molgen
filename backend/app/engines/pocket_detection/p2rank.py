import csv
import math
import os
from pathlib import Path

from app.models import Pocket
from app.services.process import run
from app.services.proteins import receptor
from app.settings import JAVA, P2RANK


def predict(db, protein, chain, folder):
    if not P2RANK:
        raise RuntimeError("P2Rank release unavailable")
    if chain is not None and chain not in protein.summary["chains"]:
        raise ValueError("Unknown chain")
    path = folder / "receptor.pdb"
    receptor(protein, path, chain)
    args = ["predict", "-f", path, "-o", folder / "out", "-threads", "2"]
    home = Path(P2RANK).parent
    if Path(P2RANK).suffix == ".bat":
        if not JAVA:
            raise RuntimeError("Java runtime unavailable")
        args = [
            JAVA,
            "-Xmx1536m",
            "-cp",
            str(home / "bin/p2rank.jar") + os.pathsep + str(home / "bin/lib/*"),
            "cz.siret.prank.program.Main",
            *args,
        ]
    else:
        args = [P2RANK, *args]
    logs = run(args, home)
    csvpath = next((folder / "out").glob("*_predictions.csv"))
    known = {r for keys in protein.summary["chains"].values() for r in keys}
    ids = []
    with csvpath.open() as file:
        for row in csv.DictReader(file):
            row = {k.strip(): v.strip() for k, v in row.items()}
            keys = [k.replace("_", ":", 1) for k in row["residue_ids"].split()]
            center = [float(row["center_" + axis]) for axis in "xyz"]
            if (
                not keys
                or not set(keys) <= known
                or not all(map(math.isfinite, center))
            ):
                raise ValueError("Unexpected P2Rank residue or coordinate")
            pocket = Pocket(
                protein_id=protein.id,
                method="P2Rank",
                residues=keys,
                center=center,
                details={
                    "rank": int(row["rank"]),
                    "probability": float(row["probability"]),
                    "score": float(row["score"]),
                    "chain": chain,
                },
            )
            db.add(pocket)
            db.flush()
            ids.append(pocket.id)
    return {"pocket_ids": ids, "engine_log": logs}
