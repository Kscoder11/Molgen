"""Compute aggregate stock resolution for one configured benchmark search."""

import hashlib
import json
import os
import random
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
from aizynthfinder.aizynthfinder import AiZynthFinder
from aizynthfinder.search.mcts import MctsSearchTree


class BudgetReached(Exception):
    pass


def search(config, smiles, seed):
    random.seed(seed)
    np.random.seed(seed)
    planner = AiZynthFinder(configfile=str(config))
    planner.config.search.max_transforms = 6
    stock = os.getenv("AIZYNTH_STOCK", "zinc")
    policy = os.getenv("AIZYNTH_POLICY", "uspto")
    planner.expansion_policy.select(policy)
    planner.stock.select(stock)
    if os.getenv("AIZYNTH_FILTER"):
        planner.filter_policy.select(os.environ["AIZYNTH_FILTER"])
    planner.target_smiles = smiles
    planner.prepare_tree()
    if not isinstance(planner.tree, MctsSearchTree):
        raise ValueError("Benchmark evaluator requires an MCTS tree")
    # The upstream factory instantiates children with their parent's class.
    # The process owns one tree. Limit allocation before a child becomes visible.
    root = planner.tree.root
    counter = 1

    class BoundedNode(type(root)):
        def __init__(self, *args, **kwargs):
            nonlocal counter
            if counter >= 500:
                raise BudgetReached
            super().__init__(*args, **kwargs)
            counter += 1

    root.__class__ = BoundedNode
    limit = planner.config.search.iteration_limit
    for _ in range(limit):
        try:
            if planner.tree.one_iteration():
                break
        except BudgetReached:
            break
        if counter >= 500:
            break
    nodes = list(planner.tree.graph(recreate=True))
    states = [node.state for node in nodes if node.state.max_transforms <= 6]
    best = max(states, key=lambda s: sum(s.in_stock_list) / len(s.in_stock_list))
    return {
        "resolved": sum(bool(x) for x in best.in_stock_list),
        "total": len(best.in_stock_list),
        "nodes": counter,
        "depth_limit": 6,
        "node_limit": 500,
        "iteration_limit": limit,
        "seed": seed,
        "stock": stock,
        "expansion_policy": policy,
        "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
        "aizynthfinder": version("aizynthfinder"),
    }


if __name__ == "__main__":
    config, out, smiles, seed = sys.argv[1:]
    Path(out).write_text(
        json.dumps(search(Path(config), smiles, int(seed))), encoding="utf-8"
    )
