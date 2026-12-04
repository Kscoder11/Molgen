import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATA = Path(os.getenv("MOLGEN_DATA", ROOT / "data/local")).resolve()
DATABASE_URL = os.getenv(
    "DATABASE_URL", "sqlite:///" + (DATA / "molgen.sqlite").as_posix()
)
RUNTIME = ROOT / ".runtime"


def executable(variable, name, candidates=()):
    override = os.getenv(variable)
    paths = [override] if override else [*candidates, shutil.which(name)]
    return next(
        (str(Path(p).resolve()) for p in paths if p and Path(p).is_file()), None
    )


VINA = executable("VINA_BIN", "vina", [RUNTIME / "vina.exe"])
P2RANK = executable("P2RANK_BIN", "prank", sorted(RUNTIME.glob("p2rank*/prank.bat")))
JAVA = executable("JAVA_BIN", "java", sorted(RUNTIME.glob("java/*/bin/java.exe")))
DIFF_REPO = Path(os.getenv("DIFFSBDD_REPO", RUNTIME / "DiffSBDD")).resolve()
DIFF_PY = executable(
    "DIFFSBDD_PYTHON", "__absent__", [ROOT / ".venv-generation/Scripts/python.exe"]
)
CHECKPOINT = Path(
    os.getenv("DIFFSBDD_CHECKPOINT", RUNTIME / "crossdocked_fullatom_cond.ckpt")
).resolve()
REFERENCE = ROOT / "data/1HEW.pdb"
REFERENCE_HASH = "297680cf76f0b5ab8342116682078ed5aac87103785ed9e1bca165f31a47ebb9"


def protein_path(protein):
    return DATA / (protein.sha256 + "." + protein.format)
