import math

import numpy as np
from app.services.proteins import parse
from rdkit import Chem
from rdkit.Chem import AllChem
from scipy.spatial import cKDTree


def physical(
    mol,
    receptor,
    tolerance=0.5,
    max_strain=15.0,
    clash_coefficient=0.5,
    strain_coefficient=0.05,
    radii=None,
):
    table = Chem.GetPeriodicTable()
    overrides = radii or {}

    def radius(element):
        return (
            overrides[element]
            if element in overrides
            else table.GetRvdw(table.GetAtomicNumber(element))
        )

    atoms = [
        a for a in parse(receptor.read_bytes(), "pdb").get_atoms() if a.element != "H"
    ]
    tree = cKDTree([a.coord for a in atoms])
    ligand = Chem.RemoveHs(mol)
    clashes = 0
    contacts = set()
    rr = [radius(a.element.title()) for a in atoms]
    for a, pos in zip(ligand.GetAtoms(), ligand.GetConformer().GetPositions()):
        r = radius(a.GetSymbol())
        for i in tree.query_ball_point(pos, max(4.0, r + max(rr) - tolerance)):
            d = np.linalg.norm(pos - atoms[i].coord)
            if d < 4.0:
                contacts.add(
                    f"{atoms[i].parent.parent.id}:{atoms[i].parent.id[1]}{atoms[i].parent.id[2].strip()}"
                )
            if d < r + rr[i] - tolerance:
                clashes += 1
    relaxed = Chem.AddHs(ligand, addCoords=True)
    strain = None
    if AllChem.UFFHasAllMoleculeParams(relaxed):
        ff = AllChem.UFFGetMoleculeForceField(relaxed)
        before = ff.CalcEnergy()
        if ff.Minimize(maxIts=1500) == 0:
            strain = max(0.0, before - ff.CalcEnergy())
    score = (
        None
        if strain is None
        else math.exp(
            -clash_coefficient * clashes
            - strain_coefficient * max(0.0, strain - max_strain)
        )
    )
    return {
        "contacts": len(contacts),
        "contact_residues": sorted(contacts),
        "heavy_atom_clashes": clashes,
        "uff_strain_kcal_mol": strain,
        "experimental_physical_score": score,
    }
