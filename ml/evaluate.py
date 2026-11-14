"""Evaluate a cached six-class model; export confusion matrix and abstention metrics."""
import argparse
import json
from pathlib import Path

from data import LABELS, load_manifest, manifest_digest


def metrics(confusion):
    total = sum(map(sum, confusion))
    if not total:
        raise ValueError("No evaluation samples")
    per_class = {}
    for i, label in enumerate(LABELS):
        tp = confusion[i][i]
        support = sum(confusion[i])
        predicted = sum(row[i] for row in confusion)
        precision = tp / predicted if predicted else 0.0
        recall = tp / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1, "support": support}
    represented = [v for v in per_class.values() if v["support"]]
    return {"n": total, "accuracy": sum(confusion[i][i] for i in range(len(LABELS))) / total, "macroF1RepresentedClasses": sum(v["f1"] for v in represented) / len(represented), "perClass": per_class, "confusionMatrix": confusion, "confusionOrder": LABELS}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("--model", default="models/trash-net")
    parser.add_argument("--split", choices=["val", "test"], default="test")
    parser.add_argument("--output", default="data/evaluation.json")
    args = parser.parse_args()
    rows = load_manifest(args.manifest)
    evaluation = [r for r in rows if r["split"] == args.split]
    if not evaluation:
        raise ValueError("Selected evaluation split has no images")
    import torch
    from PIL import Image, ImageOps
    from transformers import AutoImageProcessor, AutoModelForImageClassification
    processor = AutoImageProcessor.from_pretrained(args.model, local_files_only=True, trust_remote_code=False)
    model = AutoModelForImageClassification.from_pretrained(args.model, local_files_only=True, trust_remote_code=False, use_safetensors=True).eval()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    if len(model.config.id2label) != 6:
        raise ValueError("Expected six-class Trash-Net model")
    matrix = [[0] * len(LABELS) for _ in LABELS]
    accepted, accepted_correct = 0, 0
    predictions = []
    with torch.inference_mode():
        for record in evaluation:
            with Image.open(record["path"]) as image:
                inputs = processor(images=ImageOps.exif_transpose(image).convert("RGB"), return_tensors="pt").to(device)
            scores = torch.softmax(model(**inputs).logits[0], dim=-1).cpu().tolist()
            order = sorted(range(6), key=lambda i: scores[i], reverse=True)
            pred = order[0]
            actual = LABELS.index(record["label"])
            matrix[actual][pred] += 1
            abstained = scores[pred] < .65 or scores[pred] - scores[order[1]] < .15 or LABELS[pred] == "trash"
            if not abstained:
                accepted += 1
                accepted_correct += int(pred == actual)
            predictions.append({"sha256": record["sha256"], "actual": record["label"], "predicted": LABELS[pred], "abstained": abstained, "uncalibratedScore": scores[pred]})
    result = metrics(matrix)
    result.update({"manifestSha256": manifest_digest(rows), "split": args.split, "modelPath": args.model, "coverage": accepted / len(evaluation), "selectiveAccuracy": accepted_correct / accepted if accepted else None, "predictions": predictions, "limitations": "Closed-set material evaluation only. Does not validate disposal recommendation accuracy, contamination handling, OOD rejection, or environmental savings. Independent captures are required because base model used TrashNet."})
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote measured results for {len(evaluation)} images to {output}")


if __name__ == "__main__":
    main()
