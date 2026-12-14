import unittest

from scripts.prepare919 import separate, PHONE, creator
from scripts.train919 import check


class TestPhase919(unittest.TestCase):
    def test_creator_split(self):
        def photo(author, model=PHONE):
            return dict(model=model, attribution={'Artist': {'value':author}})
        photos = [photo('a'),photo('a'),photo('b'),photo('B','other'),photo('c'),photo('')]
        valid, train = separate(photos,{'c'})
        self.assertEqual(valid,[photos[2]])
        self.assertEqual(train,photos[:2])
        self.assertTrue({creator(r) for r in valid}.isdisjoint(creator(r) for r in train))
        with self.assertRaises(ValueError):
            separate(photos,{'c','b'})

    def test_leakage(self):
        train = [dict(sha='a',group='x'),dict(sha='c')]
        check(train,[dict(sha='b',group='y')])
        with self.assertRaises(ValueError):
            check(train,[dict(sha='a',group='z')])
        with self.assertRaises(ValueError):
            check(train,[dict(sha='b',group='x')])
