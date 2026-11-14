"""Validation-only selection invariants; no ML dependencies or training required."""
import json
from pathlib import Path
import tempfile
import unittest

from evaluate_transfer import select_candidate


class TransferSelectionTest(unittest.TestCase):
    def candidate(self, root, name, score, manifest="fixed-sha", skip=True):
        directory = Path(root) / name
        directory.mkdir()
        (directory / "training-run.json").write_text(json.dumps({"manifestSha256": manifest, "arguments": {"skip_test": skip}, "architecture": name}))
        (directory / "selected-validation.json").write_text(json.dumps({"epoch": 2, "metrics": {"macroF1RepresentedClasses": score}}))
        return str(directory)

    def test_validation_winner_needs_no_test_or_checkpoint_files(self):
        with tempfile.TemporaryDirectory() as root:
            first = self.candidate(root, "resnet18", .7)
            second = self.candidate(root, "efficientnet_b0", .8)
            winner, records = select_candidate([first, second], "fixed-sha")
            self.assertEqual(winner["architecture"], "efficientnet_b0")
            self.assertEqual(len(records), 2)

    def test_stable_tie_uses_declared_candidate_order(self):
        with tempfile.TemporaryDirectory() as root:
            first = self.candidate(root, "resnet18", .8)
            second = self.candidate(root, "efficientnet_b0", .8)
            self.assertEqual(select_candidate([first, second], "fixed-sha")[0]["architecture"], "resnet18")

    def test_rejects_previously_tested_or_different_manifest_candidate(self):
        with tempfile.TemporaryDirectory() as root:
            for name, kwargs in [("resnet18", {"skip": False}), ("efficientnet_b0", {"manifest": "other-sha"})]:
                directory = self.candidate(root, name, .8, **kwargs)
                with self.assertRaises(ValueError):
                    select_candidate([directory], "fixed-sha")


if __name__ == "__main__":
    unittest.main()
