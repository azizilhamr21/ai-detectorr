import unittest

import numpy as np

from scripts.train914 import compare, masks


class TrainingComparison(unittest.TestCase):
    def test_partitions(self):
        train, evaluation = masks(np.array(['old', 'extra', 'dev', 'phone', 'hdr', 'openfake', 'new']))
        self.assertEqual(train.tolist(), [True, True, False, False, False, False, True])
        self.assertEqual(evaluation.tolist(), [False, False, False, True, True, True, False])
        with self.assertRaises(ValueError):
            masks(np.array(['test']))

    def test_equal_counts_can_hide_changes(self):
        result = compare(np.array([0, 0, 1]), np.array([1., 0., 1.]), np.array([0., 1., 1.]))
        self.assertEqual(result['before'], result['after'])
        self.assertEqual(result['fixed'], 1)
        self.assertEqual(result['lost'], 1)
        self.assertEqual(result['after']['fp'], 1)

    def test_reject_invalid_scores(self):
        with self.assertRaises(ValueError):
            compare(np.array([1]), np.array([1.]), np.array([np.nan]))
