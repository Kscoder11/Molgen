import math

from rdkit import Chem, DataStructs, rdBase
from rdkit.Chem import QED, AllChem, Descriptors, Lipinski, rdFingerprintGenerator
from rdkit.Contrib.SA_Score import sascorer


def descriptors(mol):
    mol = Chem.RemoveHs(mol)
    Chem.SanitizeMol(mol)
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    donors = Lipinski.NumHDonors(mol)
    acceptors = Lipinski.NumHAcceptors(mol)
    return {
        "mw": mw,
        "logp": logp,
        "hbd": donors,
        "hba": acceptors,
        "rotatable": Lipinski.NumRotatableBonds(mol),
        "qed": QED.qed(mol),
        "sa": sascorer.calculateScore(mol),
        "lipinski": mw <= 500 and logp <= 5 and donors <= 5 and acceptors <= 10,
        "sa_method": "Ertl RDKit Contrib",
        "rdkit": rdBase.rdkitVersion,
    }


def conformer(smiles, seed):
    mol = Chem.MolFromSmiles(smiles)
    if (
        mol is None
        or not 1 <= mol.GetNumHeavyAtoms() <= 160
        or len(Chem.GetMolFrags(mol)) != 1
    ):
        raise ValueError("A connected molecule with 1–160 heavy atoms is required")
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    if AllChem.EmbedMolecule(mol, params) != 0:
        raise ValueError("ETKDG embedding failed")
    if not AllChem.UFFHasAllMoleculeParams(mol):
        raise ValueError("Missing UFF atom parameters")
    if AllChem.UFFOptimizeMolecule(mol, maxIters=1000) != 0:
        raise ValueError("UFF minimization did not converge")
    return mol


def valid_3d(mol):
    return (
        mol is not None
        and mol.GetNumAtoms() > 0
        and mol.GetNumConformers() > 0
        and mol.GetConformer().Is3D()
        and all(
            math.isfinite(x) for pt in mol.GetConformer().GetPositions() for x in pt
        )
        and len(Chem.GetMolFrags(mol)) == 1
    )


def diversity(smiles):
    if len(smiles) < 2:
        return None
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in smiles]
    total = sum(
        sum(DataStructs.BulkTanimotoSimilarity(fp, fps[:i]))
        for i, fp in enumerate(fps)
        if i
    )
    return 1 - total / (len(fps) * (len(fps) - 1) / 2)
