"""Evaluate the checksum-pinned ChEMBL classifier using the upstream count fingerprint."""

import hashlib
import json
import pickle
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem


def evaluate(weights, smiles):
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    if digest != "7ca8461207e76ded1224f393e7bdb21973b5c6caece2a4e550e6396efe2cf9f7":
        raise ValueError("Unknown RAscore model hash")
    with weights.open("rb") as file:
        classifier = pickle.load(file)

    def probability(s):
        mol = Chem.MolFromSmiles(s)
        if mol is None:
            raise ValueError("Invalid SMILES for RAscore")
        fp = AllChem.GetMorganFingerprint(mol, 3, useCounts=True, useFeatures=False)
        counts = np.zeros(2048, dtype=np.int32)
        for i, n in fp.GetNonzeroElements().items():
            counts[i % 2048] += n
        return float(classifier.predict_proba(counts.reshape(1, -1))[0, 1])

    control = probability("CC1=CN=C(C(=C1OC)C)CS(=O)C2=NC3=C(N2)C=C(C=C3)OC")
    if abs(control - 0.9556329) > 1e-5:
        raise ValueError("Omeprazole reference prediction outside tolerance")
    return {
        "ra_probability": probability(smiles),
        "control_probability": control,
        "weights_sha256": digest,
        "xgboost": version("xgboost"),
    }


if __name__ == "__main__":
    weights, out, smiles = sys.argv[1:]
    Path(out).write_text(json.dumps(evaluate(Path(weights), smiles)), encoding="utf-8")
