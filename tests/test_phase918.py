import unittest
from collections import Counter

from PIL import Image

from scripts.features918 import augment, plan
from scripts.train918 import check_split, weights


class TestPhase918(unittest.TestCase):
    def test_class_and_source_balance(self):
        rows = [dict(sha=str(i), label=i % 2) for i in range(1200)]
        jobs = list(plan(rows))
        self.assertEqual(Counter((mode, r['label']) for r, mode in jobs),
                         {(mode, y): n for mode, n in [('source', 600), ('screen', 250), ('jpeg', 250)]
                          for y in (0, 1)})
        keys = [r['sha'] for r, mode in jobs]
        totals = Counter()
        for key, w in zip(keys, weights(keys)):
            totals[key] += w
        self.assertEqual(set(totals.values()), {1.})

    def test_split(self):
        rows = [dict(sha='a', label=0), dict(sha='b', label=1)]
        check_split(rows, {'c'})
        with self.assertRaises(ValueError):
            check_split(rows, {'a'})
        with self.assertRaises(ValueError):
            check_split(rows * 2, set())
        with self.assertRaises(ValueError):
            check_split(rows + [dict(sha='d', label=1)], set())

    def test_resize(self):
        im = Image.new('RGB', (1600, 800))
        self.assertEqual(augment(im, 'jpeg').size, (1280, 640))
        self.assertEqual(augment(im, 'screen').size, (720, 360))
        self.assertEqual(im.size, (1600, 800))
        with self.assertRaises(ValueError):
            augment(im, 'unknown')
