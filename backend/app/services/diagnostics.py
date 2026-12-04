import base64
import hashlib
import json
import os
import sys

from app.models import Checkpoint, Metric, RewardEvaluation, Trajectory
from app.services.process import run
from app.settings import ROOT


def diagnostic(db, job, folder):
    python = os.environ.get("POLICY_PYTHON", sys.executable)
    run(
        [
            python,
            "-m",
            "app.engines.reinforcement_learning.diagnostic",
            folder,
            job.config["seed"],
        ],
        ROOT / "backend",
        180,
    )
    record = json.loads((folder / "diagnostic.json").read_text(encoding="utf-8"))
    for step in record["transitions"]:
        db.add(Trajectory(job_id=job.id, t=step["t"], data=step))
    db.add(RewardEvaluation(job_id=job.id, values=record["rewards"]))
    for epoch, row in enumerate(record["epochs"], 1):
        db.add(Metric(job_id=job.id, epoch=epoch, values=row))
    binary = base64.b64decode(record["checkpoint"])
    ckpt = Checkpoint(
        job_id=job.id, sha256=hashlib.sha256(binary).hexdigest(), data=binary
    )
    db.add(ckpt)
    db.flush()
    return {
        "kind": "numerical control",
        "checkpoint_id": ckpt.id,
        "sha256": ckpt.sha256,
        "transitions": 64,
        "epochs": record["epochs"],
        "held_out": record["comparison"],
        "config": record["config"],
    }
