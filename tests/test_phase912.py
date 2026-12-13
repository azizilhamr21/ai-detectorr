import unittest
from unittest.mock import patch

import numpy as np

from scripts.fetch912 import page
from scripts.train912 import Index, fit, margin, metrics


class PhotoTests(unittest.TestCase):
    def test_duplicate_content_and_near_duplicates(self):
        index = Index()
        self.assertTrue(index.add({'phone', 'pixels'}, 0))
        self.assertFalse(index.add({'pixels'}, 255))
        self.assertFalse(index.add({'new'}, 31))
        self.assertTrue(index.add({'new'}, 63))

    @patch('scripts.fetch912.read')
    def test_training_page_only(self, read):
        read.return_value = b'{"rows":[{"row_idx":2599},{"row_idx":2600},{"row_idx":2700}]}'
        self.assertEqual(page(2600, 100), [{'row_idx': 2600}])
        self.assertIn('split=train&', read.call_args.args[0])

    def test_balanced_fit_and_fixed_threshold(self):
        x = np.array([[0., 1.], [0., 1.], [1., 1.]])
        y = np.array([0, 0, 1])
        scores = margin(x, fit(x, y))
        self.assertEqual(metrics(y, scores)['correct'], 3)
        self.assertEqual(metrics(y, np.array([0., 2., -1.])),
                         dict(n=3, correct=1, tp=0, fp=1))
        with self.assertRaises(ValueError):
            metrics(y, np.full(3, np.nan))
