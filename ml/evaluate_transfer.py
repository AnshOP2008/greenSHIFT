"""Freeze the best validation-only candidate, then evaluate its test split once.

All candidates must share the same grouped manifest. Do not rerun selection or
change the models after looking at this test output. Same-source test metrics
are not a benchmark of unseen real-world photographs or disposal correctness.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from data import LABELS, load_manifest, manifest_digest
from evaluate import metrics
from train_transfer import build_model


def select_candidate(candidates, manifest_sha):
    records = []
    for directory in map(Path, candidates):
        run = json.loads((directory / "training-run.json").read_text())
        selected = json.loads((directory / "selected-validation.json").read_text())
        if run["manifestSha256"] != manifest_sha or not run["arguments"].get("skip_test"):
            raise ValueError("Candidates must use this manifest and --skip-test")
        records.append({"directory": str(directory), "architecture": run["architecture"],
                        "validationMacroF1": selected["metrics"]["macroF1RepresentedClasses"],
                        "selectedEpoch": selected["epoch"]})
    # Stable ties favor the first declared candidate, never test metrics.
    return max(records, key=lambda r: r["validationMacroF1"]), records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--candidates", nargs="+", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("Use an empty output directory; preserve frozen evaluation records")
    rows = load_manifest(args.manifest)
    digest = manifest_digest(rows)
    winner, candidates = select_candidate(args.candidates, digest)
    directory = Path(winner["directory"])
    winning_run = json.loads((directory / "training-run.json").read_text())
    config = json.loads((directory / "config.json").read_text())
    checkpoint = directory / "best_model.pt"
    checkpoint_sha = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    frozen = {"selectionRule": "maximum validation macro-F1; ties favor first declared candidate", "winner": winner,
              "candidates": candidates, "manifestSha256": digest, "checkpointSha256": checkpoint_sha, "testUsedForSelection": False}
    # Durable selection is recorded before any test images are opened.
    (output / "frozen-selection.json").write_text(json.dumps(frozen, indent=2))
    import torch
    from PIL import Image, ImageOps
    from torchvision import transforms
    torch.set_num_threads(2)
    if args.device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested; no CPU fallback")
        free, total = torch.cuda.mem_get_info()
        budget = min(total * .5, free - 1024 ** 3)
        if budget < 2 * 1024 ** 3:
            raise RuntimeError("Insufficient safe GPU memory budget")
        torch.cuda.set_per_process_memory_fraction(budget / total, 0)
    model = build_model(config["architecture"], pretrained=False)
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    model.to(args.device).eval()
    normalization = config["normalization"]
    transform = transforms.Compose([transforms.Resize(config["resizeSize"]), transforms.CenterCrop(config["inputSize"]), transforms.ToTensor(), transforms.Normalize(normalization["mean"], normalization["std"])])
    matrix = [[0] * len(LABELS) for _ in LABELS]
    predictions = []
    accepted = correct = 0
    with torch.inference_mode():
        for row in rows:
            if row["split"] != "test":
                continue
            with Image.open(row["path"]) as source:
                image = transform(ImageOps.exif_transpose(source).convert("RGB")).unsqueeze(0).to(args.device)
            scores = model(image)[0].softmax(-1).cpu().tolist()
            order = sorted(range(len(LABELS)), key=lambda i: scores[i], reverse=True)
            predicted, actual = order[0], LABELS.index(row["label"])
            matrix[actual][predicted] += 1
            abstained = scores[predicted] < .65 or scores[predicted] - scores[order[1]] < .15 or LABELS[predicted] == "trash"
            accepted += int(not abstained)
            correct += int(not abstained and predicted == actual)
            predictions.append({"sha256": row["sha256"], "actual": row["label"], "predicted": LABELS[predicted], "uncalibratedScore": scores[predicted], "abstained": abstained})
    counts = Counter(r["label"] for r in rows if r["split"] == "train")
    majority = max(LABELS, key=lambda label: counts[label])
    baseline = [[0] * len(LABELS) for _ in LABELS]
    for row in rows:
        if row["split"] == "test":
            baseline[LABELS.index(row["label"])][LABELS.index(majority)] += 1
    result = {"test": metrics(matrix), "majorityClassBaseline": metrics(baseline), "majorityClassSelectedFromTraining": majority,
              "testEvaluations": 1, "coverage": accepted / len(predictions), "selectiveAccuracy": correct / accepted if accepted else None,
              "predictions": predictions, "frozenSelection": frozen,
              "datasetProvenance": winning_run.get("datasetProvenance"),
              "limitations": "Same-source grouped holdout; heuristic near-duplicate grouping and physical-item independence not established. " + str((winning_run.get("datasetProvenance") or {}).get("limitations", "")) + " Uncalibrated closed-set scores. Abstention heuristic was fixed before test, not validated for OOD rejection. No environmental outcome measurement."}
    (output / "metrics.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({"winner": winner, "accuracy": result["test"]["accuracy"], "macroF1": result["test"]["macroF1RepresentedClasses"]}), flush=True)


if __name__ == "__main__":
    main()
