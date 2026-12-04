import math

DEFAULT = {"affinity": 0.40, "qed": 0.25, "synthesis": 0.20, "validity": 0.15}


def rank(props, dock, weights):
    if (
        set(weights) != set(DEFAULT)
        or any(not math.isfinite(w) or w < 0 for w in weights.values())
        or not math.isclose(sum(weights.values()), 1, abs_tol=1e-6)
    ):
        raise ValueError("Four nonnegative weights must sum to one")
    clip = lambda v: max(0, min(1, v))
    terms = {
        "affinity": clip((-dock.score - 4) / 8) if dock else None,
        "qed": props["qed"],
        "synthesis": clip((10 - props["sa"]) / 9),
        "validity": dock.validation.get("passed") if dock else None,
    }
    missing = [k for k, v in terms.items() if v is None and weights[k] > 0]
    return (
        None
        if missing
        else sum(weights[k] * v for k, v in terms.items() if v is not None)
    ), {"normalized": terms, "missing": missing, "weights": weights}
