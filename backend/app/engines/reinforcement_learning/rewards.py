"""Candidate interpretations of unspecified equations, kept separate from RankForge."""

import math


def terminal(valid, ra, resolved, total, vina, physical, mix=0.5):
    if not valid:
        return {
            "reward": 0.0,
            "synthesis": 0.0,
            "affinity": 0.0,
            "physical": 0.0,
            "reason": "invalid molecule",
        }
    if not all(
        isinstance(x, (int, float)) and math.isfinite(x)
        for x in (ra, vina, physical, mix)
    ):
        raise ValueError("Missing finite terminal measurement")
    if not all(0 <= x <= 1 for x in (ra, physical, mix)):
        raise ValueError("Invalid normalized measurement")
    if ra >= 0.5:
        if (
            not isinstance(total, int)
            or not isinstance(resolved, int)
            or not 0 <= resolved <= total
            or total < 1
        ):
            raise ValueError("Gated search needs resolved and total precursor counts")
        tier2 = 1.0 if resolved == total else 0.5 if resolved * 2 >= total else 0.0
        synthesis = (1 - mix) * ra + mix * tier2
    else:
        synthesis = ra * (1 - mix)
    z = (vina + 7) / 1.5
    affinity = (math.exp(-max(z, 0)) / (1 + math.exp(-abs(z)))) ** 2
    return {
        "reward": 0.45 * synthesis + 0.35 * affinity + 0.20 * physical,
        "synthesis": synthesis,
        "affinity": affinity,
        "physical": physical,
    }
