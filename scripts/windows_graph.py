"""Use OpenBabel's string converters to avoid the POSIX temporary file reopen."""

from openbabel import openbabel as ob
from rdkit import Chem


def make_mol_openbabel(positions, atom_types, atom_decoder):
    lines = [str(len(positions)), ""]
    for label, (x, y, z) in zip(atom_types, positions):
        lines.append(f"{atom_decoder[int(label)]} {x:.3f} {y:.3f} {z:.3f}")
    converter = ob.OBConversion()
    converter.SetInAndOutFormats("xyz", "sdf")
    structure = ob.OBMol()
    if not converter.ReadString(structure, "\n".join(lines) + "\n"):
        raise ValueError("OpenBabel could not read sampled coordinates")
    parsed = Chem.MolFromMolBlock(
        converter.WriteString(structure), sanitize=False, removeHs=False
    )
    if parsed is None:
        raise ValueError("OpenBabel graph could not be imported into RDKit")
    graph = Chem.RWMol()
    for atom in parsed.GetAtoms():
        graph.AddAtom(Chem.Atom(atom.GetSymbol()))
    graph.AddConformer(parsed.GetConformer(0))
    for bond in parsed.GetBonds():
        graph.AddBond(bond.GetBeginAtomIdx(), bond.GetEndAtomIdx(), bond.GetBondType())
    return graph
