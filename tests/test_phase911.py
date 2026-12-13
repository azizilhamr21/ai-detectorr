import unittest

import numpy as np

from scripts.evaluate911 import threshold


class ThresholdTests(unittest.TestCase):
    def test_stricter_version_and_ties(self):
        data = np.zeros((30, 2))
        data[:3] = [[1, 5], [2, 4], [3, 4]]
        limit = threshold(data)
        self.assertEqual(limit, 4)
        self.assertEqual((data > limit).sum(0).tolist(), [0, 1])

    def test_no_lowering(self):
        self.assertEqual(threshold(-np.ones((30, 2))), 0)

    def test_invalid_development_set(self):
        for data in [np.empty((60, 2)), np.full((30, 2), np.nan)]:
            with self.assertRaises(ValueError):
                threshold(data)
