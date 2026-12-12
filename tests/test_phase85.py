import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import torch
from PIL import Image
from torchvision.transforms import ToTensor

from scripts import transfer_probe as probe


class ProbeTests(unittest.TestCase):
    def test_balanced_and_reproducible(self):
        rows = [(str(i), i % 2) for i in range(32)]
        selected = probe.sample(rows, 6, 85)
        self.assertEqual(selected, probe.sample(rows, 6, 85))
        self.assertEqual(len(set(selected)), 12)
        self.assertEqual(sum(y for _, y in selected), 6)
        with self.assertRaises(ValueError):
            probe.sample(rows, 17, 85)

    def test_augmentation_only_when_requested(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.png"
            image = Image.new("RGB", (4, 4))
            image.putpixel((0, 0), (255, 0, 0))
            image.save(path)
            args = (torch.nn.Identity(), ToTensor(), [(path, 1)], "cpu")
            original, _ = probe.extract(*args)
            pair, labels = probe.extract(*args, augment=True)
            self.assertEqual(len(original), 1)
            np.testing.assert_array_equal(pair[1], original[0, :, :, ::-1])
            np.testing.assert_array_equal(labels, [1, 1])

    def test_confusion_and_ties(self):
        scores = probe.summarize(np.array([-1, 1, 0, -1]), np.array([0, 0, 1, 1]), 2)
        self.assertEqual(scores["false_positive"], 1)
        self.assertEqual(scores["false_negative"], 2)
        self.assertEqual(scores["calibrated"]["accuracy"], .25)

    def test_reject_changed_weights_before_load(self):
        with TemporaryDirectory() as tmp, patch.object(probe, "ROOT", Path(tmp)):
            folder = Path(tmp) / ".cache/torch/hub/checkpoints"
            folder.mkdir(parents=True)
            weights = probe.WEIGHTS["efficientnet_b0"][0]
            (folder / weights.url.split("/")[-1]).write_bytes(b"invalid")
            with patch.object(torch, "load") as load:
                with self.assertRaises(ValueError):
                    probe.load_backbone("efficientnet_b0", "cpu")
                load.assert_not_called()
