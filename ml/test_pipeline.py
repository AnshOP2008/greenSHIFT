"""Dependency-free checks for leakage prevention, metrics and honest fallback."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from waste_model import classify, guidance
from data import load_manifest
from evaluate import metrics


class PipelineTests(unittest.TestCase):
    def test_missing_model_does_not_guess(self):
        with patch.dict(os.environ, {"GREENSHIFT_ENABLE_ML": "0"}):
            result = classify(b"not a real image")
        self.assertFalse(result["available"])
        self.assertIsNone(result["material"])
        self.assertEqual(result["alternatives"], [])

    def test_duplicate_images_cannot_cross_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.jpg").write_bytes(b"same-image-content")
            (root / "b.jpg").write_bytes(b"same-image-content")
            manifest = root / "manifest.csv"
            manifest.write_text("path,label,split,item_id\na.jpg,plastic,train,a\nb.jpg,plastic,test,b\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "crosses splits"):
                load_manifest(manifest)

    def test_same_physical_item_cannot_cross_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.jpg").write_bytes(b"front")
            (root / "b.jpg").write_bytes(b"back")
            manifest = root / "manifest.csv"
            manifest.write_text("path,label,split,item_id\na.jpg,plastic,train,same-item\nb.jpg,plastic,test,same-item\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "crosses splits"):
                load_manifest(manifest)

    def test_metrics_handle_missing_classes_without_invented_support(self):
        matrix = [[0] * 6 for _ in range(6)]
        matrix[0][0], matrix[0][1], matrix[1][1] = 2, 1, 1
        result = metrics(matrix)
        self.assertEqual(result["n"], 4)
        self.assertEqual(result["accuracy"], .75)
        self.assertEqual(result["perClass"]["plastic"]["support"], 0)

    def test_hazardous_routes_do_not_claim_ordinary_recyclability(self):
        self.assertIn("dedicated", guidance("battery")["stream"])
        self.assertEqual(guidance("not-a-material")["material"], "unknown")
        self.assertTrue(guidance("paper", contaminated=True)["needsClarification"])


if __name__ == "__main__":
    unittest.main()

