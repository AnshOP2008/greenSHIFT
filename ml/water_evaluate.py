"""Original, dependency-free benchmark for externally supplied dated water forecasts.

No training, downloading, threshold fitting or synthetic result generation occurs.
Run --help for the explicit CSV contract and required chronological boundaries.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import date
from pathlib import Path

REQUIRED = {
    "issue_date", "target_date", "horizon_days", "observed_discharge_m3s",
    "forecast_discharge_m3s", "initial_discharge_m3s",
}


def finite(value, field):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric {field}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite {field}")
    return result


def read_forecasts(filename):
    source = Path(filename)
    with source.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError("Required CSV columns: " + ",".join(sorted(REQUIRED)))
        records = list(reader)
    rows, keys = [], set()
    for index, raw in enumerate(records, start=2):
        issue, target = date.fromisoformat(raw["issue_date"]), date.fromisoformat(raw["target_date"])
        horizon = int(raw["horizon_days"])
        if horizon not in {1, 2, 3} or (target - issue).days != horizon:
            raise ValueError(f"Line {index}: horizon must be 1/2/3 calendar days and match target_date - issue_date")
        # Optional site ID is necessary when comparing several catchments/gauges.
        site = raw.get("site_id", "single-site").strip() or "single-site"
        key = (site, issue, horizon)
        if key in keys:
            raise ValueError(f"Line {index}: duplicate site/issue/horizon")
        keys.add(key)
        row = {"site_id": site, "issue_date": issue, "target_date": target, "horizon_days": horizon}
        for field in ("observed_discharge_m3s", "forecast_discharge_m3s", "initial_discharge_m3s"):
            row[field] = finite(raw[field], field)
            if row[field] < 0:
                raise ValueError(f"Line {index}: discharge cannot be negative")
        probability = raw.get("forecast_probability", "").strip()
        row["forecast_probability"] = finite(probability, "forecast_probability") if probability else None
        if row["forecast_probability"] is not None and not 0 <= row["forecast_probability"] <= 1:
            raise ValueError(f"Line {index}: probability must be in [0,1]")
        inundation = raw.get("observed_inundation", "").strip()
        if inundation not in {"", "0", "1"}:
            raise ValueError(f"Line {index}: observed_inundation must be 0 or 1")
        row["observed_inundation"] = int(inundation) if inundation else None
        rows.append(row)
    if not rows:
        raise ValueError("No forecast records supplied")
    rows.sort(key=lambda r: (r["issue_date"], r["site_id"], r["horizon_days"]))
    return rows


def temporal_partition(rows, validation_start, test_start):
    """Purge targets overlapping the next interval; no random splitting."""
    validation_start, test_start = date.fromisoformat(validation_start), date.fromisoformat(test_start)
    if validation_start >= test_start:
        raise ValueError("validation_start must be earlier than test_start")
    partitions = {"train": [], "validation": [], "test": [], "purged": []}
    for row in rows:
        issue, target = row["issue_date"], row["target_date"]
        if issue < validation_start:
            split = "train" if target < validation_start else "purged"
        elif issue < test_start:
            split = "validation" if target < test_start else "purged"
        else:
            split = "test"
        partitions[split].append(row)
    return partitions


def binary_metrics(actual, predicted):
    if len(actual) != len(predicted) or not actual:
        raise ValueError("Nonempty equally sized labels and predictions are required")
    counts = Counter((int(a), int(p)) for a, p in zip(actual, predicted))
    tp, fp, fn, tn = counts[1, 1], counts[0, 1], counts[1, 0], counts[0, 0]
    return {
        "n": len(actual), "true_positives": tp, "false_alarms": fp, "misses": fn, "true_negatives": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f2": 5 * tp / (5 * tp + 4 * fn + fp) if 5 * tp + 4 * fn + fp else None,
        "false_positive_rate": fp / (fp + tn) if fp + tn else None,
        "false_alarm_ratio": fp / (tp + fp) if tp + fp else None,
        "positive_label_count": tp + fn,
    }


def benchmark(rows, discharge_threshold, label_mode="discharge-proxy", probability_threshold=None, score_definition=None):
    threshold = finite(discharge_threshold, "discharge threshold")
    if threshold <= 0:
        raise ValueError("Discharge threshold must be positive and fixed before testing")
    if label_mode not in {"discharge-proxy", "inundation"}:
        raise ValueError("Unknown label mode")
    if probability_threshold is not None:
        probability_threshold = finite(probability_threshold, "probability threshold")
        if not 0 <= probability_threshold <= 1:
            raise ValueError("Probability threshold must be in [0,1]")
    result = {}
    for horizon in (1, 2, 3):
        group = [r for r in rows if r["horizon_days"] == horizon]
        if not group:
            result[str(horizon)] = {"n": 0, "status": "No held-out records for this horizon"}
            continue
        if label_mode == "inundation" and any(r["observed_inundation"] is None for r in group):
            raise ValueError("Inundation evaluation requires observed_inundation for every evaluated row")
        if probability_threshold is not None and any(r["forecast_probability"] is None for r in group):
            raise ValueError("Probability-based warnings require a probability for every evaluated row")
        actual = [int(r["observed_discharge_m3s"] >= threshold) if label_mode == "discharge-proxy" else r["observed_inundation"] for r in group]
        predicted = [int(r["forecast_probability"] >= probability_threshold) if probability_threshold is not None else int(r["forecast_discharge_m3s"] >= threshold) for r in group]
        persistence = [int(r["initial_discharge_m3s"] >= threshold) for r in group]
        scored = [(a, r["forecast_probability"]) for a, r in zip(actual, group) if r["forecast_probability"] is not None]
        if scored and not score_definition:
            raise ValueError("Supply --score-definition describing the scored event and probability provenance")
        forecast_metrics = binary_metrics(actual, predicted)
        forecast_metrics.update({
            "brier_score": sum((p - a) ** 2 for a, p in scored) / len(scored) if scored else None,
            "scored_n": len(scored),
            "discharge_mae_m3s": sum(abs(r["forecast_discharge_m3s"] - r["observed_discharge_m3s"]) for r in group) / len(group),
        })
        baseline_metrics = binary_metrics(actual, persistence)
        baseline_metrics["discharge_mae_m3s"] = sum(abs(r["initial_discharge_m3s"] - r["observed_discharge_m3s"]) for r in group) / len(group)
        result[str(horizon)] = {"n": len(group), "forecast": forecast_metrics, "persistence": baseline_metrics, "sites": sorted({r["site_id"] for r in group})}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="Dated issue/target forecasts; see ml/water-manifest.example.csv")
    parser.add_argument("--validation-start", required=True, help="YYYY-MM-DD chronological validation boundary")
    parser.add_argument("--test-start", required=True, help="YYYY-MM-DD chronological test boundary")
    parser.add_argument("--discharge-threshold", type=float, required=True, help="Fixed, externally justified discharge threshold in m3/s; one comparable threshold per run")
    parser.add_argument("--label-mode", choices=["discharge-proxy", "inundation"], default="discharge-proxy")
    parser.add_argument("--probability-threshold", type=float, help="Optional frozen warning decision threshold on forecast_probability")
    parser.add_argument("--score-definition", help="Required with supplied probabilities; describe the event, model and provenance")
    parser.add_argument("--output", default="data/water-evaluation.json")
    args = parser.parse_args()
    rows = read_forecasts(args.csv)
    partitions = temporal_partition(rows, args.validation_start, args.test_start)
    if not partitions["test"]:
        raise ValueError("No held-out test rows after the requested boundary")
    result = {
        "input_sha256": hashlib.sha256(Path(args.csv).read_bytes()).hexdigest(),
        "label_mode": args.label_mode,
        "label_definition": f"Observed discharge >= {args.discharge_threshold} m3/s; NOT an observed inundation label" if args.label_mode == "discharge-proxy" else "Externally supplied binary observed_inundation label; label provenance requires independent review",
        "arguments": vars(args), "split_counts": {key: len(value) for key, value in partitions.items()},
        "evaluated_split": "test", "horizon_unit": "calendar days (not exact-hour lead time)",
        "by_horizon": benchmark(partitions["test"], args.discharge_threshold, args.label_mode, args.probability_threshold, args.score_definition),
        "limitations": [
            "No model is trained and no threshold is fitted by this evaluator.",
            "Forecast inputs must have been available at issue time; dated CSV fields cannot prove this.",
            "Persistence uses initial_discharge_m3s, which must be observed/available at issue time.",
            "F2 weights recall more heavily but does not establish an operational miss/false-alarm cost ratio.",
            "Daily rows are not independent flood events; this is sample-level evaluation, not event-based warning lead-time validation.",
            "One threshold is applied per run; do not pool catchments with incompatible thresholds.",
            "A Brier score alone is not a calibration study or evidence of superiority over climatology.",
        ],
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Wrote held-out evaluation for {len(partitions['test'])} forecast rows to {output}")


if __name__ == "__main__":
    main()
