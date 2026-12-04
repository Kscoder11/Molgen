"""Exact replay for a factorized Gaussian/categorical stochastic policy.

The provider supplies distribution parameters in a fixed external reference frame.
This module does not interpret DiffSBDD's projected continuous feature trajectories.
"""

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

import torch
from torch.distributions import Categorical, Independent, Normal, kl_divergence


@dataclass
class Transition:
    x: torch.Tensor
    h: torch.Tensor
    pocket: torch.Tensor
    t: int
    next_x: torch.Tensor
    next_h: torch.Tensor
    old_x: torch.Tensor
    old_h: torch.Tensor

    @property
    def old(self):
        return self.old_x + self.old_h


def distributions(policy, x, h, pocket, t):
    mean, scale, logits = policy(x, h, pocket, t)
    if mean.shape != x.shape or logits.shape[:-1] != h.shape:
        raise ValueError("Policy output shape mismatch")
    return Independent(Normal(mean, scale, validate_args=True), 2), Independent(
        Categorical(logits=logits, validate_args=True), 1
    )


@torch.no_grad()
def collect(policy, x, h, pocket, steps):
    if steps < 1:
        raise ValueError("At least one stochastic transition is required")
    trajectory = []
    for t in reversed(range(1, steps + 1)):
        coord, atom = distributions(policy, x, h, pocket, t)
        nx, nh = coord.sample(), atom.sample()
        trajectory.append(
            Transition(
                x.detach(),
                h.detach(),
                pocket.detach(),
                t,
                nx,
                nh,
                coord.log_prob(nx),
                atom.log_prob(nh),
            )
        )
        x, h = nx, nh
    return trajectory


class PocketStats:
    def __init__(self, decay=0.9):
        if not 0 <= decay < 1:
            raise ValueError("EMA decay outside [0,1)")
        self.decay = decay
        self.moments = {}

    def normalize(self, rewards, pocket_ids):
        if len(rewards) != len(pocket_ids) or not torch.isfinite(rewards).all():
            raise ValueError("Invalid reward batch")
        adv = torch.empty_like(rewards)
        for key in pocket_ids.unique():
            mask = pocket_ids == key
            r = rewards[mask].detach()
            mean, second = r.mean().item(), r.square().mean().item()
            prior = self.moments.get(int(key))
            if prior:
                mean = self.decay * prior[0] + (1 - self.decay) * mean
                second = self.decay * prior[1] + (1 - self.decay) * second
            self.moments[int(key)] = (mean, second)
            adv[mask] = (r - mean) / (max(0, second - mean**2) ** 0.5 + 1e-8)
        return adv.detach()


def transition_terms(policy, reference, step):
    args = step.x, step.h, step.pocket, step.t
    x, h = distributions(policy, *args)
    with torch.no_grad():
        rx, rh = distributions(reference, *args)
    new = x.log_prob(step.next_x) + h.log_prob(step.next_h)
    return (new - step.old).exp(), kl_divergence(x, rx) + kl_divergence(h, rh)


def objective(ratio, advantage, kl, epsilon, beta):
    clipped = ratio.clamp(1 - epsilon, 1 + epsilon)
    return -(torch.minimum(ratio * advantage, clipped * advantage) - beta * kl).mean()


class Optimizer:
    def __init__(self, policy, lr=1e-5, epsilon=0.2, beta=0.01, decay=0.9):
        self.policy = policy.eval()
        self.reference = deepcopy(policy).eval().requires_grad_(False)
        self.optimizer = torch.optim.Adam(policy.parameters(), lr=lr)
        self.stats = PocketStats(decay)
        self.epsilon = epsilon
        self.beta = beta
        self.iteration = 0

    def update(self, trajectory, terminal_rewards, pocket_ids, epochs=4):
        adv = self.stats.normalize(terminal_rewards.detach(), pocket_ids)
        summary = []
        for epoch in range(epochs):
            pairs = [
                transition_terms(self.policy, self.reference, s) for s in trajectory
            ]
            ratios, kls = (torch.stack(x) for x in zip(*pairs))
            if epoch == 0 and not torch.allclose(
                ratios, torch.ones_like(ratios), atol=1e-5, rtol=1e-5
            ):
                raise ValueError(
                    "Stored action likelihood does not match collection policy"
                )
            loss = objective(ratios, adv, kls, self.epsilon, self.beta)
            if not torch.isfinite(loss):
                raise FloatingPointError("Non-finite policy loss")
            self.optimizer.zero_grad()
            loss.backward()
            grad = torch.nn.utils.clip_grad_norm_(
                self.policy.parameters(), 1.0, error_if_nonfinite=True
            )
            self.optimizer.step()
            summary.append(
                {
                    "loss": loss.item(),
                    "kl": kls.mean().item(),
                    "mean_ratio": ratios.mean().item(),
                    "clip_fraction": ((ratios - 1).abs() > self.epsilon)
                    .float()
                    .mean()
                    .item(),
                    "gradient_norm": grad.item(),
                }
            )
        self.iteration += 1
        return summary

    def save(self, path, config):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "policy": self.policy.state_dict(),
            "reference": self.reference.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "moments": self.stats.moments,
            "decay": self.stats.decay,
            "epsilon": self.epsilon,
            "beta": self.beta,
            "iteration": self.iteration,
            "rng": torch.get_rng_state(),
            "cuda_rng": torch.cuda.get_rng_state_all()
            if torch.cuda.is_available()
            else [],
            "config": config,
        }
        with NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            torch.save(record, f)
        temp.replace(path)

    def restore(self, path):
        record = torch.load(path, weights_only=True, map_location="cpu")
        self.policy.load_state_dict(record["policy"])
        self.reference.load_state_dict(record["reference"])
        self.optimizer.load_state_dict(record["optimizer"])
        self.stats.moments = record["moments"]
        self.stats.decay = record["decay"]
        self.epsilon = record["epsilon"]
        self.beta = record["beta"]
        self.iteration = record["iteration"]
        torch.set_rng_state(record["rng"])
        if record["cuda_rng"]:
            torch.cuda.set_rng_state_all(record["cuda_rng"])
        return record["config"]
