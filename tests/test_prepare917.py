import unittest

from scripts.prepare917 import balance, combined


class TestDataset917(unittest.TestCase):
    def test_round_robin_reproducible(self):
        rows = [dict(model=k, sha=str(i)) for i, k in enumerate('aaab')]
        selected = balance(rows, 2)
        self.assertEqual({r['model'] for r in selected}, {'a', 'b'})
        self.assertEqual(selected, balance(rows[::-1], 2))
        with self.assertRaises(ValueError):
            balance(rows, 5)

    def test_train_only(self):
        base = [('old', 'a', 0, 'photo'), ('new', 'b', 1, 'ai'),
                ('new', 'c', 1, 'ai'), ('phone', 'd', 0, 'validation'),
                ('dev', 'e', 0, 'dev'), ('openfake', 'f', 1, 'regression')]
        rows = combined(base, [dict(sha='g', label=0, model='phone'),
                               dict(sha='h', label=1, model='ai')])
        self.assertEqual({r['sha'] for r in rows}, set('abgh'))
        self.assertEqual(len(base), 6)
        with self.assertRaises(ValueError):
            combined(base, [dict(sha='a', label=0, model='phone'),
                            dict(sha='h', label=1, model='ai')])
