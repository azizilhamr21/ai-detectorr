import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from local_client import local_client

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import main
from app.detector import Detector
from scripts.train_pairs import partition, passes, report


class PairedTests(unittest.TestCase):
    def test_split_groups_and_unseen_generator(self):
        rows = [(f"real_{i:06}", g, "sha", None if g == "real" else f"{p:08x}")
                for i, p in enumerate([1, 1, 70, 90, 90])
                for g in ("real", "sd15", "sdxl", "kandinsky22")]
        split = partition(rows)
        self.assertEqual([len(split[k]) for k in ("train", "validation", "test")], [6, 3, 8])
        for key in ("train", "validation"):
            self.assertNotIn("kandinsky22", [x[1] for x in split[key]])
        self.assertEqual(split, {k: list(reversed(v)) for k, v in partition(rows[::-1]).items()})

    def test_invalid_source_or_prompt(self):
        with self.assertRaises(ValueError):
            partition([("../x", "sd15", "", "a")])
        with self.assertRaises(ValueError):
            partition([("real_000001", "sd15", "", "aa"), ("real_000001", "sdxl", "", "bb")])

    def test_limits_require_all_groups(self):
        counts = {"real": (9, 10), "sd15": (8, 10), "sdxl": (8, 10)}
        self.assertFalse(passes(counts))
        counts["kandinsky22"] = (8, 10)
        self.assertTrue(passes(counts))
        counts["real"] = (8, 10)
        self.assertFalse(passes(counts))

    def test_ties_and_counts(self):
        result = report(np.array([0, 1, -1]), np.array([0, 0, 1]), ["real", "real", "sdxl"], 1)
        self.assertEqual(result["correct_total"], {"real": [1, 2], "sdxl": [0, 1]})


class ReadinessTests(unittest.TestCase):
    def test_info_does_not_load_unchecked_weights(self):
        with tempfile.TemporaryDirectory() as tmp, local_client(self, main.app) as client:
            detector = Detector(Path(tmp) / "unused.pt")
            with patch.object(main, "detector", detector):
                info = client.get("/api/info").json()
                self.assertEqual(info["model_status"], "missing")
                self.assertEqual(info["image_detection"], "unavailable")
                detector.path.touch()
                self.assertEqual(client.get("/api/info").json()["model_status"], "unchecked")
                self.assertIsNone(detector.model)
                detector.model = object()
                self.assertEqual(client.get("/api/info").json()["model_status"], "loaded")
