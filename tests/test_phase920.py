import unittest

import numpy as np

from scripts.train920 import folds, summarize


class TestPhase920(unittest.TestCase):
    def test_fold_groups_and_coverage(self):
        groups = np.repeat(np.arange(50),2)
        y = groups % 2
        visits = np.zeros(len(y))
        for train, held in folds(y,groups):
            self.assertFalse(set(groups[train]) & set(groups[held]))
            visits[held] += 1
        np.testing.assert_array_equal(visits,np.ones(len(y)))

    def test_agreement_keeps_denominator(self):
        scores = {'916':np.array([-1.,1.,1.,0.]), '919':np.array([1.,1.,-1.,0.])}
        y = np.array([0,1,1,0])
        group = summarize(y,scores,np.ones(4,dtype=bool))
        self.assertEqual(group['agree'], dict(n=2,tp=1,fp=0,correct=2,ai_sources=1))
        self.assertEqual(group['919']['n'],4)
        self.assertEqual(summarize(y,scores,np.array([True,False,True,False]))['agree']['n'],0)
