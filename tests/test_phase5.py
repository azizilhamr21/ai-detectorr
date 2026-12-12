import unittest
from scripts.evaluate_model import metrics
class EvaluationTests(unittest.TestCase):
    def test_perfect(self):
        m=metrics([0,1],[.1,.9]); self.assertEqual(m['accuracy'],1); self.assertEqual(m['roc_auc'],1)
    def test_errors(self):
        m=metrics([0,0,1,1],[.1,.9,.2,.8]); self.assertEqual(m['confusion_matrix'],[[1,1],[1,1]]); self.assertEqual(m['f1_ai'],.5)
    def test_tie(self):
        self.assertEqual(metrics([0,1],[.5,.9])['accuracy'],1)
