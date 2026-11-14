"""Evaluate frozen external crops with our trained bundle and real app inference.

Run only after final architecture/threshold choices are frozen. Never use this
external set for model or threshold selection. No images are sent to an API.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
import platform
from pathlib import Path
import sys
import time

from data import LABELS
from evaluate import metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise ValueError("Preserve external evaluation; output already exists")
    manifest_path = Path(args.manifest).resolve()
    manifest_payload = manifest_path.read_bytes()
    dataset = json.loads(manifest_payload)
    directory = Path(args.model).resolve()
    config = json.loads((directory / "config.json").read_text())
    if config.get("architecture") not in {"resnet18", "efficientnet_b0"}:
        raise ValueError("Only our trained transfer bundles supported; no upstream waste checkpoint")
    os.environ["GREENSHIFT_MODEL_PATH"] = str(directory)
    os.environ["GREENSHIFT_ENABLE_ML"] = "1"
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import waste_model
    waste_model._engine = None
    matrix = [[0]*len(LABELS) for _ in LABELS]
    predictions, failures = [], []
    accepted = accepted_correct = 0
    ood_total = ood_flagged = 0
    latencies = []
    for record in dataset["records"]:
        image = (manifest_path.parent / record["path"]).read_bytes()
        if hashlib.sha256(image).hexdigest() != record["sha256"]:
            raise ValueError("Benchmark crop hash mismatch")
        started = time.perf_counter()
        result = waste_model.classify(image)
        elapsed = time.perf_counter() - started
        if not result.get("available"):
            failures.append({"imageId": record["imageId"], "reason": result.get("message")})
            continue
        label = record["label"]
        predicted = result["material"]
        is_ood = label not in LABELS
        if is_ood:
            ood_total += 1
            ood_flagged += int(result["ambiguous"])
        else:
            matrix[LABELS.index(label)][LABELS.index(predicted)] += 1
            accepted += int(not result["ambiguous"])
            accepted_correct += int(not result["ambiguous"] and predicted == label)
        latencies.append(elapsed)
        predictions.append({"imageId": record["imageId"], "path": record["path"], "actual": label, "predicted": predicted, "ambiguous": result["ambiguous"], "scores": result["alternatives"], "seconds": elapsed})
    supported = sum(map(sum,matrix))
    ordered = sorted(latencies[1:])
    result = {"dataset": dataset["source"], "manifestSha256": hashlib.sha256(manifest_payload).hexdigest(), "checkpointSha256": hashlib.sha256((directory / "best_model.pt").read_bytes()).hexdigest(), "architecture": config["architecture"], "attempted": len(dataset["records"]), "successful": len(predictions), "failures": failures, "supportedClassMetrics": metrics(matrix) if supported else None, "coverageSupported": accepted/supported if supported else None, "selectiveAccuracySupported": accepted_correct/accepted if accepted else None, "oodAnnotatedCount": ood_total, "oodFlaggedByFixedHeuristic": ood_flagged, "coldFirstInferenceSeconds": latencies[0] if latencies else None, "warmMedianSeconds": ordered[len(ordered)//2] if ordered else None, "warmP95Seconds": ordered[min(len(ordered)-1,int(.95*len(ordered)))] if ordered else None, "predictions": predictions, "counts": dict(Counter(r["label"] for r in dataset["records"])), "limitations": dataset["limitations"], "selectionPolicy": "Model and heuristic must be frozen before this evaluation. All app suggestions still require user confirmation. Ambiguous is an uncalibrated softmax heuristic, not verified OOD detection."}
    output.parent.mkdir(parents=True, exist_ok=True)
    torch = waste_model._engine[0] if waste_model._engine else None
    result["runtime"] = {"platform": platform.system(), "processor": platform.processor(),
                         "device": waste_model._engine[3] if waste_model._engine else None,
                         "torch": str(torch.__version__) if torch else None,
                         "computeThreads": torch.get_num_threads() if torch else None}
    output.write_text(json.dumps(result, indent=2))
    print(json.dumps({key:result[key] for key in ("attempted","successful","supportedClassMetrics","coverageSupported","selectiveAccuracySupported","oodAnnotatedCount")}))


if __name__ == "__main__":
    main()
