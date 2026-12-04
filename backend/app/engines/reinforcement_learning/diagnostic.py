"""Deterministic acceptance experiment for the stochastic optimizer on labelled points.

The reference policy is initialized analytically. These results verify the math
and must never be joined to molecular performance evaluations.
"""

import base64
import json
import sys
from pathlib import Path

import torch
from app.engines.reinforcement_learning.objective import Optimizer, collect
from torch import nn


class PointPolicy(nn.Module):
    def __init__(self):
        super().__init__()
        self.pull = nn.Parameter(torch.tensor(0.15))
        self.type_bias = nn.Parameter(torch.tensor(0.1))

    def forward(self, x, h, pocket, t):
        direction = pocket[:, None] - x
        mean = x + self.pull * direction / t
        logit = self.type_bias + 0.15 * h + 0.1 * direction.norm(dim=-1)
        return mean, torch.full_like(mean, 0.4), torch.stack((logit, -logit), -1)


def batch(policy, seed, held_out=False):
    torch.manual_seed(seed)
    group = torch.arange(16) % 2
    centers = (
        torch.tensor([[2.0, -1.0, 0.5], [-1.0, 2.0, 0.5]])
        if held_out
        else torch.tensor([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]])
    )
    p = centers[group]
    x = torch.randn(16, 3, 3) + p[:, None]
    h = torch.randint(2, (16, 3))
    trajectory = collect(policy, x, h, p, 4)
    final = trajectory[-1]
    geometry = torch.exp(-(final.next_x - p[:, None]).square().mean((1, 2)))
    labels = (final.next_h == 0).float().mean(dim=1)
    return trajectory, group, 0.75 * geometry + 0.25 * labels, geometry, labels


def run(folder, seed):
    torch.set_num_threads(1)
    opt = Optimizer(PointPolicy(), lr=0.002)
    traj, groups, rewards, geom, labels = batch(opt.policy, seed)
    metrics = opt.update(traj, rewards, groups)
    before = batch(opt.reference, seed + 1, True)[2].mean().item()
    after = batch(opt.policy, seed + 1, True)[2].mean().item()
    config = {
        "seed": seed,
        "learning_rate": 0.002,
        "steps": 4,
        "batch": 16,
        "epochs": 4,
        "kind": "labelled-point numerical control",
    }
    checkpoint = folder / "checkpoint.pt"
    opt.save(checkpoint, config)
    replay = Optimizer(PointPolicy())
    replay.restore(checkpoint)
    if not torch.equal(
        batch(replay.policy, seed + 1, True)[2], batch(opt.policy, seed + 1, True)[2]
    ):
        raise RuntimeError("Checkpoint replay mismatch")
    serialize = lambda step: {
        k: (v.tolist() if isinstance(v, torch.Tensor) else v)
        for k, v in vars(step).items()
    }
    return {
        "config": config,
        "transitions": [serialize(s) for s in traj],
        "rewards": {
            "terminal": rewards.tolist(),
            "geometry": geom.tolist(),
            "labels": labels.tolist(),
            "groups": groups.tolist(),
        },
        "epochs": metrics,
        "comparison": {"reference": before, "updated": after},
        "checkpoint": base64.b64encode(checkpoint.read_bytes()).decode("ascii"),
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    (folder / "diagnostic.json").write_text(
        json.dumps(run(folder, int(sys.argv[2]))), encoding="utf-8"
    )
