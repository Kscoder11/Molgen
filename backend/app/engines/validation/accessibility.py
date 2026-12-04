import json
import os
from pathlib import Path

from app.engines.reinforcement_learning.rewards import terminal
from app.services.process import run
from app.settings import ROOT, RUNTIME, executable


def evaluate(molecule, docking, folder):
    runtime = executable(
        "RASCORE_PYTHON", "__absent__", [ROOT / ".venv-ra/Scripts/python.exe"]
    )
    weights = Path(os.getenv("RASCORE_MODEL", RUNTIME / "RAscore.pkl"))
    if not runtime or not weights.is_file():
        raise ValueError("RAscore interpreter or pinned classifier is missing")
    result = folder / "ra.json"
    run(
        [runtime, ROOT / "scripts/rascore.py", weights, result, molecule.smiles],
        folder,
        180,
    )
    data = json.loads(result.read_text())
    data["molecule_id"] = molecule.id
    route = {}
    data["route_status"] = "below RA gate"
    if data["ra_probability"] >= 0.5:
        python = executable(
            "AIZYNTH_PYTHON", "__absent__", [ROOT / ".venv-routes/Scripts/python.exe"]
        )
        config = Path(os.getenv("AIZYNTH_CONFIG", RUNTIME / "routes.yml"))
        if not python or not config.is_file():
            return {
                **data,
                "route_status": "stock or policy unavailable",
                "reward": None,
            }
        out = folder / "route.json"
        run(
            [
                python,
                ROOT / "scripts/route_evaluation.py",
                config,
                out,
                molecule.smiles,
                molecule.provenance["seed"],
            ],
            folder,
            900,
        )
        route = json.loads(out.read_text())
        data.update(route_status="evaluated", route=route)
    data["reward"] = None
    if docking and docking.validation.get("experimental_physical_score") is not None:
        data["dock_id"] = docking.id
        data["reward"] = terminal(
            True,
            data["ra_probability"],
            route.get("resolved"),
            route.get("total"),
            docking.score,
            docking.validation["experimental_physical_score"],
        )
    return data
