from test_runtime import activate

activate()
import unittest

import numpy as np
from app.engines.ranking.score import DEFAULT, rank
from app.engines.validation.chemistry import conformer, diversity, valid_3d
from app.engines.validation.physical import physical
from app.settings import REFERENCE
from rdkit import Chem


class ChemistryTests(unittest.TestCase):
    def test_distance_and_strain(self):
        m = conformer("CCO", 42)
        for i, pos in enumerate(m.GetConformer().GetPositions()):
            m.GetConformer().SetAtomPosition(i, pos + np.array([100.0, 100.0, 100.0]))
        out = physical(m, REFERENCE)
        self.assertEqual(out["heavy_atom_clashes"], 0)
        self.assertEqual(out["contacts"], 0)
        self.assertGreaterEqual(out["uff_strain_kcal_mol"], 0.0)
        self.assertTrue(valid_3d(m))
        self.assertFalse(valid_3d(Chem.MolFromSmiles("CCO")))

    def test_ranking_missing_and_diversity(self):
        p = {"qed": 0.8, "sa": 1}
        value, parts = rank(p, None, DEFAULT)
        self.assertIsNone(value)
        self.assertEqual(parts["missing"], ["affinity", "validity"])
        self.assertAlmostEqual(diversity(["CCO", "CCO"]), 0.0)
        self.assertGreater(diversity(["CCO", "c1ccccc1"]), 0.5)
        self.assertIsNone(diversity(["CCO"]))
