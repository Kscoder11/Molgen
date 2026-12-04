import math
import re
import sys
from importlib.metadata import version

from app.engines.validation.physical import physical
from app.services.process import run
from app.services.proteins import receptor
from app.settings import VINA
from rdkit import Chem


def dock(protein, pocket, molecule, cfg, folder):
    if not VINA:
        raise RuntimeError("AutoDock Vina executable unavailable")
    rec = folder / "protein.pdb"
    receptor(protein, rec)
    ligand = Chem.AddHs(
        Chem.MolFromMolBlock(molecule.sdf, removeHs=False), addCoords=True
    )
    ligpath = folder / "ligand.sdf"
    w = Chem.SDWriter(str(ligpath))
    w.write(ligand)
    w.close()
    logs = []

    def meeko(module, *args):
        logs.append(run([sys.executable, "-m", "meeko.cli." + module, *args], folder))

    meeko("mk_prepare_receptor", "--read_pdb", rec, "-o", "receptor", "-p")
    meeko("mk_prepare_ligand", "-i", ligpath, "-o", "ligand.pdbqt")
    cmd = [
        VINA,
        "--receptor",
        "receptor.pdbqt",
        "--ligand",
        "ligand.pdbqt",
        "--seed",
        cfg["seed"],
        "--cpu",
        2,
        "--exhaustiveness",
        cfg["exhaustiveness"],
        "--num_modes",
        1,
        "--out",
        "pose.pdbqt",
    ]
    for axis, center in zip("xyz", pocket.center):
        cmd.extend(["--center_" + axis, center, "--size_" + axis, cfg["box_size"]])
    logs.append(run(cmd, folder))
    match = re.search(
        r"REMARK VINA RESULT:\s+([-\d.]+)", (folder / "pose.pdbqt").read_text()
    )
    if not match or not math.isfinite(float(match[1])):
        raise ValueError("Missing finite Vina score")
    meeko("mk_export", "pose.pdbqt", "-s", "pose.sdf")
    posefile = folder / "pose.sdf"
    pose = next(iter(Chem.SDMolSupplier(str(posefile), removeHs=False)))
    if pose is None:
        raise ValueError("Vina pose could not be reconstructed")
    results = physical(pose, rec)
    try:
        from posebusters import PoseBusters

        frame = PoseBusters(config="dock").bust(
            mol_pred=posefile, mol_cond=rec, full_report=False
        )
        checks = {
            k: bool(v)
            for k, v in frame.iloc[0].items()
            if str(frame[k].dtype) == "bool"
        }
        results.update(
            passed=all(checks.values()) if checks else None,
            checks=checks,
            posebusters=version("posebusters"),
        )
    except Exception as exc:
        results.update(passed=None, validation_error=str(exc))
    results.update(
        engine="AutoDock Vina", meeko=version("meeko"), box_center=pocket.center
    )
    return float(match[1]), posefile.read_text(), results, "\n".join(logs)[-5000:]
