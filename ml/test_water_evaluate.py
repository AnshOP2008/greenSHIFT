"""Synthetic fixtures verify evaluator arithmetic only; they are not model results."""
import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path

from water_evaluate import benchmark, binary_metrics, read_forecasts, temporal_partition


def record(issue, target, horizon=1, actual=20, predicted=20, initial=10, probability=None, inundation=None):
    return {"site_id": "synthetic-fixture", "issue_date": date.fromisoformat(issue), "target_date": date.fromisoformat(target), "horizon_days": horizon, "observed_discharge_m3s": actual, "forecast_discharge_m3s": predicted, "initial_discharge_m3s": initial, "forecast_probability": probability, "observed_inundation": inundation}


class WaterEvaluationTests(unittest.TestCase):
    def test_temporal_split_purges_targets_crossing_each_boundary(self):
        rows = [
            record("2020-12-30", "2020-12-31"),
            record("2020-12-31", "2021-01-01"),
            record("2021-12-30", "2021-12-31"),
            record("2021-12-31", "2022-01-01"),
            record("2022-01-01", "2022-01-02"),
        ]
        split = temporal_partition(rows, "2021-01-01", "2022-01-01")
        self.assertEqual({k: len(v) for k, v in split.items()}, {"train": 1, "validation": 1, "test": 1, "purged": 2})

    def test_false_alarms_misses_and_f2_are_measured(self):
        result = binary_metrics([1, 1, 0, 0], [1, 0, 1, 0])
        self.assertEqual(result["false_alarms"], 1)
        self.assertEqual(result["misses"], 1)
        self.assertEqual(result["precision"], .5)
        self.assertEqual(result["recall"], .5)
        self.assertEqual(result["f2"], .5)

    def test_brier_and_persistence_baseline_for_each_horizon(self):
        rows = [
            record("2022-01-01", "2022-01-02", actual=30, predicted=30, initial=10, probability=.8),
            record("2022-01-02", "2022-01-03", actual=10, predicted=10, initial=10, probability=.2),
            record("2022-01-01", "2022-01-04", horizon=3, actual=40, predicted=10, initial=40),
        ]
        result = benchmark(rows, 25, score_definition="Synthetic fixture event probability; never a model claim")
        self.assertAlmostEqual(result["1"]["forecast"]["brier_score"], .04)
        self.assertEqual(result["1"]["forecast"]["misses"], 0)
        self.assertEqual(result["1"]["persistence"]["misses"], 1)
        self.assertEqual(result["3"]["forecast"]["misses"], 1)
        self.assertEqual(result["2"]["n"], 0)

    def test_inundation_is_not_inferred_from_discharge(self):
        row = record("2022-01-01", "2022-01-02", actual=100, predicted=100, inundation=0)
        result = benchmark([row], 25, label_mode="inundation")
        self.assertEqual(result["1"]["forecast"]["false_alarms"], 1)
        row["observed_inundation"] = None
        with self.assertRaisesRegex(ValueError, "observed_inundation"):
            benchmark([row], 25, label_mode="inundation")

    def test_probabilities_need_explicit_score_semantics(self):
        row = record("2022-01-01", "2022-01-02", probability=.8)
        with self.assertRaisesRegex(ValueError, "score-definition"):
            benchmark([row], 25)

    def test_empty_positive_class_has_undefined_recall_not_perfect_recall(self):
        result = binary_metrics([0, 0], [0, 0])
        self.assertIsNone(result["recall"])
        self.assertIsNone(result["precision"])
        self.assertIsNone(result["f2"])

    def test_csv_rejects_mismatched_horizon_and_duplicate_origins(self):
        fields = ["issue_date", "target_date", "horizon_days", "observed_discharge_m3s", "forecast_discharge_m3s", "initial_discharge_m3s"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(fields)
                writer.writerow(["2022-01-01", "2022-01-04", "1", "10", "10", "10"])
            with self.assertRaisesRegex(ValueError, "horizon"):
                read_forecasts(path)
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(fields)
                writer.writerow(["2022-01-01", "2022-01-02", "1", "10", "10", "10"])
                writer.writerow(["2022-01-01", "2022-01-02", "1", "10", "10", "10"])
            with self.assertRaisesRegex(ValueError, "duplicate"):
                read_forecasts(path)


if __name__ == "__main__":
    unittest.main()
