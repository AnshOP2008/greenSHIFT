"""Fine-tune a cached classifier on an explicitly supplied, leakage-checked manifest.

Example: python ml/train.py data/manifest.csv --model models/trash-net --output models/pilot
No dataset download, remote code, or automatic split is performed.
"""
import argparse
import json
import random
from pathlib import Path

from data import LABELS, load_manifest, manifest_digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("--model", default="models/trash-net")
    parser.add_argument("--output", default="models/pilot")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--full-finetune", action="store_true")
    args = parser.parse_args()
    rows = load_manifest(args.manifest)
    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "val"]
    if not train_rows or not val_rows:
        raise ValueError("Both train and validation splits are required; test is never used for model selection")
    import numpy as np
    import torch
    from PIL import Image, ImageOps
    from transformers import AutoImageProcessor, AutoModelForImageClassification
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    torch.use_deterministic_algorithms(True, warn_only=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = AutoImageProcessor.from_pretrained(args.model, local_files_only=True, trust_remote_code=False)
    model = AutoModelForImageClassification.from_pretrained(args.model, local_files_only=True, trust_remote_code=False, use_safetensors=True)
    if len(model.config.id2label) != len(LABELS):
        raise ValueError("This script requires the six-class Trash-Net architecture")
    if not args.full_finetune:
        for parameter in model.parameters():
            parameter.requires_grad = False
        if not hasattr(model, "classifier"):
            raise ValueError("Expected model.classifier; inspect architecture before training")
        for parameter in model.classifier.parameters():
            parameter.requires_grad = True
    model.config.id2label = dict(enumerate(LABELS))
    model.config.label2id = {label: i for i, label in enumerate(LABELS)}
    model.to(device)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.learning_rate)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    def batch(records):
        images = []
        for record in records:
            with Image.open(record["path"]) as image:
                images.append(ImageOps.exif_transpose(image).convert("RGB"))
        inputs = processor(images=images, return_tensors="pt").to(device)
        inputs["labels"] = torch.tensor([LABELS.index(r["label"]) for r in records], device=device)
        return inputs

    history, best = [], float("inf")
    for epoch in range(args.epochs):
        model.train()
        random.shuffle(train_rows)
        total = 0.0
        for start in range(0, len(train_rows), args.batch_size):
            records = train_rows[start:start + args.batch_size]
            optimizer.zero_grad(set_to_none=True)
            loss = model(**batch(records)).loss
            loss.backward()
            optimizer.step()
            total += float(loss.detach()) * len(records)
        model.eval()
        val_loss = 0.0
        with torch.inference_mode():
            for start in range(0, len(val_rows), args.batch_size):
                records = val_rows[start:start + args.batch_size]
                val_loss += float(model(**batch(records)).loss) * len(records)
        val_loss /= len(val_rows)
        history.append({"epoch": epoch + 1, "trainLoss": total / len(train_rows), "validationLoss": val_loss})
        print(json.dumps(history[-1]))
        if val_loss < best:
            best = val_loss
            model.save_pretrained(output, safe_serialization=True)
            processor.save_pretrained(output)
    provenance = {"arguments": vars(args), "manifest_sha256": manifest_digest(rows), "device": device, "history": history, "test_used_for_selection": False, "warning": "Base model already trained on TrashNet. A TrashNet test split cannot establish independent real-world generalization. Use newly captured held-out items, locations and dates."}
    (output / "training-run.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

