import unittest
from io import BytesIO

import numpy as np
from PIL import Image
from scripts.calibrate import fit, measure
from scripts.external_eval import variants


class CalibrationTests(unittest.TestCase):
    def test_uniform_score(self):
        metrics = measure([0, 0], [0, 1])
        self.assertEqual(metrics["ece"], 0)
        self.assertEqual(metrics["brier"], .25)
        self.assertAlmostEqual(metrics["nll"], np.log(2))
        self.assertEqual(metrics["accuracy"], .5)

    def test_endpoint_bins_do_not_cancel(self):
        metrics = measure([-1000, 1000], [1, 0])
        for key in ("ece", "brier"):
            self.assertEqual(metrics[key], 1)
        self.assertEqual(metrics["nll"], 1000)

    def test_temperature_preserves_labels(self):
        data = ([-4, -4, 4, 4, 4, 4], [0, 0, 1, 1, 1, 0])
        t = fit(*data)
        raw, adjusted = measure(*data), measure(*data, t)
        self.assertGreater(t, 1)
        self.assertLess(adjusted["nll"], raw["nll"])
        self.assertEqual(raw["accuracy"], adjusted["accuracy"])

    def test_bad_inputs(self):
        for z, y in [([], []), ([0], [2]), ([np.nan], [0]), ([1], [1, 0])]:
            with self.assertRaises(ValueError):
                measure(z, y)
        with self.assertRaises(ValueError):
            fit([1], [1])
        with self.assertRaises(ValueError):
            measure([0], [0], 0)

    def test_transformations(self):
        buf = BytesIO()
        Image.new("RGB", (300, 200)).save(buf, "PNG")
        images = dict(variants(buf.getvalue()))
        self.assertEqual(images["original"].getvalue(), buf.getvalue())
        with Image.open(images["jpeg75"]) as img:
            self.assertEqual(img.format, "JPEG")
        with Image.open(images["resize128"]) as img:
            self.assertEqual(img.size, (128, 128))
