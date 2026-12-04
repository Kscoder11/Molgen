import tempfile
import unittest
from pathlib import Path

import torch
from app.engines.reinforcement_learning.objective import (
    Optimizer,
    PocketStats,
    collect,
    objective,
    transition_terms,
)
from app.engines.reinforcement_learning.rewards import terminal
from torch import nn


class NumericalPolicy(nn.Module):
    """Two-state numerical fixture without molecular interpretation."""

    def __init__(self):
        super().__init__()
        self.gain = nn.Parameter(torch.tensor(0.2))
        self.bias = nn.Parameter(torch.tensor(0.1))

    def forward(self, x, h, p, t):
        mean = x + self.gain * (p[:, None] - x) / t
        logit = self.bias + h.float() * 0.3
        return mean, torch.full_like(mean, 0.4), torch.stack((logit, -logit), -1)


class NumericalTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)
        torch.manual_seed(19)

    def test_exact_density_and_policy_update(self):
        opt = Optimizer(NumericalPolicy(), lr=0.005)
        x = torch.randn(16, 3, 3)
        h = torch.zeros(16, 3, dtype=torch.long)
        p = torch.randn(16, 3)
        traj = collect(opt.policy, x, h, p, 3)
        s = traj[0]
        mean, scale, logits = opt.policy(x, h, p, 3)
        expected = (
            -0.5 * ((s.next_x - mean) / scale) ** 2
            - scale.log()
            - 0.5 * torch.log(torch.tensor(2 * torch.pi))
        ).sum((1, 2))
        self.assertTrue(torch.allclose(s.old_x, expected, atol=2e-6))
        self.assertTrue(
            torch.allclose(
                s.old_h,
                logits.log_softmax(-1)
                .gather(-1, s.next_h.unsqueeze(-1))
                .squeeze(-1)
                .sum(1),
            )
        )
        ratio, kl = transition_terms(opt.policy, opt.reference, s)
        self.assertTrue(torch.allclose(ratio, torch.ones_like(ratio)))
        self.assertTrue((kl == 0).all())
        terminal_reward = -traj[-1].next_x.square().mean((1, 2))
        log = opt.update(traj, terminal_reward, torch.arange(16) % 2)
        self.assertGreater(log[-1]["kl"], 0)
        self.assertGreater(log[0]["gradient_norm"], 0)
        self.assertFalse(opt.reference.gain.requires_grad)
        self.assertEqual(opt.reference.gain.item(), torch.tensor(0.2).item())
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "state.pt"
            opt.save(path, {"seed": 19})
            expected = collect(opt.policy, x, h, p, 2)[-1]
            other = Optimizer(NumericalPolicy())
            self.assertEqual(other.restore(path), {"seed": 19})
            actual = collect(other.policy, x, h, p, 2)[-1]
            self.assertTrue(torch.equal(expected.next_x, actual.next_x))
            self.assertTrue(torch.equal(expected.next_h, actual.next_h))
            self.assertEqual(
                opt.optimizer.state_dict()["param_groups"],
                other.optimizer.state_dict()["param_groups"],
            )

    def test_statistics_clipping_and_penalty(self):
        ids = torch.tensor([0, 0, 1, 1])
        r = torch.tensor([0.0, 2.0, 10.0, 14.0])
        self.assertTrue(
            torch.allclose(
                PocketStats().normalize(r, ids), torch.tensor([-1.0, 1.0, -1.0, 1.0])
            )
        )
        self.assertAlmostEqual(
            objective(
                torch.tensor([2.0, 0.1]),
                torch.tensor([1.0, -1.0]),
                torch.ones(2),
                0.2,
                0.01,
            ).item(),
            -0.19,
            6,
        )

    def test_reward(self):
        self.assertEqual(terminal(False, None, None, None, None, None)["reward"], 0.0)
        a = terminal(True, 0.5, 2, 3, -7, 1.0)
        self.assertEqual(a["affinity"], 0.25)
        self.assertEqual(a["synthesis"], 0.5)
        self.assertGreater(terminal(True, 0.5, 3, 3, -9, 1.0)["reward"], a["reward"])
        with self.assertRaises(ValueError):
            terminal(True, 0.5, None, None, -7, 1.0)
