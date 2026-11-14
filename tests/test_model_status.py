"""Checkpoint evidence must match local bytes; status never loads inference."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import waste_model


class ModelStatusTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.env = patch.dict(os.environ, {"GREENSHIFT_MODEL_PATH": self.temp.name, "GREENSHIFT_ENABLE_ML": "0"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.write("config.json", {"architecture":"resnet18","checkpoint":"best_model.pt"})
        (self.directory / "best_model.pt").write_bytes(b"actual checkpoint")
        self.digest = hashlib.sha256(b"actual checkpoint").hexdigest()
        self.metrics = {"n": 8, "accuracy": .5, "macroF1RepresentedClasses": .4,
                        "perClass": {"glass":{"support":8},"trash":{"support":0}}}

    def write(self, name, value):
        (self.directory / name).write_text(json.dumps(value), encoding="utf-8")

    def test_verified_records_are_minimal_and_count_only_represented_classes(self):
        self.write("evaluation.json", {"test":self.metrics,"frozenSelection":{"checkpointSha256":self.digest},"secret":"private path"})
        self.write("external-evaluation.json", {"supportedClassMetrics":self.metrics,"checkpointSha256":self.digest})
        with patch.object(waste_model, "_load_engine", side_effect=AssertionError("No inference allowed")):
            result = waste_model.status()
        self.assertFalse(result["enabled"])
        self.assertEqual([x["kind"] for x in result["evaluations"]], ["same-source holdout","source-distinct external"])
        self.assertEqual(result["evaluations"][1]["representedClasses"], 1)
        self.assertNotIn(self.temp.name, json.dumps(result))
        self.assertNotIn("private path", json.dumps(result))

    def test_changed_checkpoint_cannot_reuse_old_evaluation(self):
        self.write("evaluation.json", {"test":self.metrics,"frozenSelection":{"checkpointSha256":self.digest}})
        (self.directory / "best_model.pt").write_bytes(b"new model")
        self.assertEqual(waste_model.status()["evaluations"], [])

    def test_phone_evidence_is_bound_to_checkpoint_and_keeps_its_scope(self):
        self.write("phone-evaluation.json", {"supportedClassMetrics":self.metrics,"checkpointSha256":self.digest,"predictions":["not public"]})
        result=waste_model.status()["evaluations"]
        self.assertEqual(result[0]["kind"],"whole-photo convenience holdout")
        self.assertNotIn("predictions",result[0])
        (self.directory/"best_model.pt").write_bytes(b"changed model")
        self.assertEqual(waste_model.status()["evaluations"],[])

    def test_missing_malformed_and_invalid_records_are_omitted(self):
        for value in [[], None, {"n":True}, {**self.metrics,"accuracy":float("nan")},
                      {**self.metrics,"perClass":{"glass":{"support":True}}},
                      {**self.metrics,"macroF1RepresentedClasses":".4"}]:
            with self.subTest(value=value):
                self.write("external-evaluation.json", {"supportedClassMetrics":value,"checkpointSha256":self.digest})
                self.assertEqual(waste_model.status()["evaluations"], [])
        (self.directory / "config.json").write_text("not JSON", encoding="utf-8")
        self.assertEqual(waste_model.status()["evaluations"], [])
        self.write("config.json", {"architecture":[]})
        self.assertEqual(waste_model.status()["evaluations"], [])

    def test_missing_checkpoint_has_no_evidence(self):
        self.write("external-evaluation.json", {"supportedClassMetrics":self.metrics,"checkpointSha256":self.digest})
        (self.directory / "best_model.pt").unlink()
        self.assertEqual(waste_model.status()["evaluations"], [])
