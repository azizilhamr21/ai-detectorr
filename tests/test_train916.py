import unittest
import numpy as np
from scripts.train916 import weights


class TestWeights916(unittest.TestCase):
    def test_reference_priority(self):
        y = np.array([0, 0, 1, 1, 1])
        w = weights(y, np.array([False, True, False, False, False]))
        self.assertAlmostEqual(w.sum(), len(y))
        self.assertAlmostEqual(w[1], 4 * w[0])
        self.assertAlmostEqual(2 * w[0], 1.6 * w[2:].sum())
        self.assertTrue((w > 0).all())
