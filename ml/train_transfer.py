"""Train ResNet18 or EfficientNet-B0 from generic ImageNet weights.

Requires torch, torchvision, Pillow, numpy and safetensors only if exporting
separately. Dataset creation is explicit: run prepare_trashnet.py beforehand.
The selected checkpoint is evaluated on test once, after validation selection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import time
from collections import Counter
from pathlib import Path

from data import LABELS, load_manifest, manifest_digest
from evaluate import metrics


def build_model(architecture, pretrained=True):
    """Shared model construction; generic ImageNet initialization only."""
    import torch
    from torchvision.models import ResNet18_Weights, EfficientNet_B0_Weights, resnet18, efficientnet_b0
    if architecture == "resnet18":
        model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pretrained else None)
        model.fc = torch.nn.Linear(model.fc.in_features, len(LABELS))
    elif architecture == "efficientnet_b0":
        model = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None)
        model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, len(LABELS))
    else:
        raise ValueError("Unsupported architecture")
    return model



def available_memory_bytes():
    """Return available physical RAM without adding a process-monitor dependency."""
    if os.name == "nt":
        import ctypes
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(name, ctypes.c_ulonglong) for name in ("totalPhysical", "availablePhysical", "totalPage", "availablePage", "totalVirtual", "availableVirtual", "extendedVirtual")]
        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise RuntimeError("Cannot determine available RAM safely")
        return status.availablePhysical
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    raise RuntimeError("Cannot determine available RAM; CPU training is disabled")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--output", default="models/resnet18-transfer")
    parser.add_argument("--architecture", choices=["resnet18", "efficientnet_b0"], default="resnet18")
    parser.add_argument("--skip-test", action="store_true", help="Validation-only candidate run; evaluate frozen winner separately")
    parser.add_argument("--allow-partial-evaluation", action="store_true", help="Explicitly allow represented-class validation/test; training still requires all six classes")
    parser.add_argument("--balance-sources", action="store_true", help="Equal expected training sampling mass per manifest source; train only")
    parser.add_argument("--initial-model", help="Warm-start only our compatible ResNet18 transfer bundle; preserves the original")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--allow-cpu", action="store_true", help="Explicitly permit resource-bounded CPU training if CUDA is unavailable or CPU was selected")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--head-epochs", type=int, default=2)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--full-finetune", action="store_true", help="Default fine-tunes layer4 and classifier only")
    args = parser.parse_args()
    if not 2 <= args.epochs <= 15 or not 1 <= args.head_epochs < args.epochs or args.patience < 1:
        parser.error("Use 2..15 epochs, 1 <= head-epochs < epochs, and positive patience")
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output / "training-run.json").exists() or (output / "best_model.pt").exists():
        raise ValueError("Output contains a prior run. Choose a new directory to preserve provenance.")
    rows = load_manifest(args.manifest)
    splits = {split: [row for row in rows if row["split"] == split] for split in ("train", "val", "test")}
    for split, records in splits.items():
        present = {r["label"] for r in records}
        if present != set(LABELS) and not (args.allow_partial_evaluation and split != "train" and len(present) >= 2):
            raise ValueError(f"{split} requires real records for all six classes")
    import numpy as np
    import torch
    import torchvision
    from PIL import Image, ImageOps
    from torch.utils.data import DataLoader, Dataset
    from torchvision import transforms
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.use_deterministic_algorithms(True, warn_only=True)
    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable. No silent CPU fallback.")
    device = "cuda" if args.device == "cuda" or (args.device == "auto" and torch.cuda.is_available()) else "cpu"
    if device == "cpu" and not args.allow_cpu:
        raise RuntimeError("CUDA is unavailable/not selected. Use --allow-cpu explicitly to permit CPU training (2 threads, batch 8).")
    cpu_memory = available_memory_bytes() if device == "cpu" else None
    if cpu_memory is not None and cpu_memory < 8 * 1024 ** 3:
        raise RuntimeError("CPU training requires at least 8 GiB available physical RAM")
    gpu = None
    if device == "cuda":
        free, total = torch.cuda.mem_get_info()
        allocation_budget = min(total * .5, free - 1024 ** 3)
        if allocation_budget < 2 * 1024 ** 3:
            raise RuntimeError("Less than 2 GiB safe GPU budget after a 1 GiB reserve and 50% total-memory cap")
        torch.cuda.set_per_process_memory_fraction(allocation_budget / total, 0)
        gpu = {"name": torch.cuda.get_device_name(0), "free_bytes_before_run": free, "total_bytes": total, "allocation_budget_bytes": int(allocation_budget)}
    batch_size = (8 if allocation_budget < 5 * 1024 ** 3 else 32) if device == "cuda" else 8
    normalization = transforms.Normalize(mean=[.485, .456, .406], std=[.229, .224, .225])
    train_transform = transforms.Compose([transforms.RandomResizedCrop(224, scale=(.65, 1.0)), transforms.RandomHorizontalFlip(), transforms.RandomRotation(15), transforms.ColorJitter(brightness=.15, contrast=.15, saturation=.1), transforms.ToTensor(), normalization])
    evaluation_transform = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(), normalization])

    class Images(Dataset):
        def __init__(self, records, transform):
            self.records, self.transform = records, transform
        def __len__(self):
            return len(self.records)
        def __getitem__(self, index):
            record = self.records[index]
            with Image.open(record["path"]) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
            return self.transform(image), LABELS.index(record["label"])

    generator = torch.Generator().manual_seed(args.seed)
    loaders = {split: DataLoader(Images(records, train_transform if split == "train" else evaluation_transform), batch_size=batch_size, shuffle=split == "train", num_workers=0, generator=generator if split == "train" else None) for split, records in splits.items()}
    if args.balance_sources:
        from torch.utils.data import WeightedRandomSampler
        source_counts = Counter(r.get("source", "") for r in splits["train"])
        if "" in source_counts or len(source_counts) < 2:
            raise ValueError("Source balancing needs at least two named training sources")
        sampler = WeightedRandomSampler([1/source_counts[r["source"]] for r in splits["train"]], len(splits["train"]), replacement=True, generator=generator)
        loaders["train"] = DataLoader(Images(splits["train"], train_transform), batch_size=batch_size, sampler=sampler, num_workers=0)
    # These are generic ImageNet weights, not a checkpoint previously fit to TrashNet.
    initial_checkpoint_sha = None
    if args.initial_model:
        initial = Path(args.initial_model)
        config = json.loads((initial / "config.json").read_text())
        expected_norm = {"mean": [.485, .456, .406], "std": [.229, .224, .225]}
        if args.architecture != "resnet18" or config.get("architecture") != "resnet18" or config.get("labels") != list(LABELS) or config.get("checkpoint") != "best_model.pt" or config.get("inputSize") != 224 or config.get("resizeSize") != 256 or config.get("normalization") != expected_norm:
            raise ValueError("Initial bundle architecture, labels or preprocessing are incompatible")
        initial_checkpoint_sha = hashlib.sha256((initial / "best_model.pt").read_bytes()).hexdigest()
        model = build_model(args.architecture, pretrained=False)
        model.load_state_dict(torch.load(initial / "best_model.pt", map_location="cpu", weights_only=True))
    else:
        model = build_model(args.architecture)
    model.to(device)
    counts = Counter(r["label"] for r in splits["train"])
    effective_counts = counts
    effective_total = len(splits["train"])
    if args.balance_sources:
        effective_counts = {label: sum(1/source_counts[r["source"]] for r in splits["train"] if r["label"] == label) for label in LABELS}
        effective_total = len(source_counts)
    class_weights = torch.tensor([effective_total / (len(LABELS) * effective_counts[label]) for label in LABELS], dtype=torch.float32, device=device)
    criterion = torch.nn.CrossEntropyLoss(weight=class_weights)

    def configure(phase):
        head = "fc." if args.architecture == "resnet18" else "classifier."
        final_stage = ("layer4.",) if args.architecture == "resnet18" else ("features.7.", "features.8.")
        for name, parameter in model.named_parameters():
            parameter.requires_grad = name.startswith(head) or (phase == "finetune" and (args.full_finetune or name.startswith(final_stage)))
        return torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-3 if phase == "head" else 1e-4, weight_decay=1e-4)

    def assess(loader):
        model.eval()
        matrix = [[0] * len(LABELS) for _ in LABELS]
        total_loss = 0.0
        with torch.inference_mode():
            for images, labels in loader:
                images, labels = images.to(device), labels.to(device)
                logits = model(images)
                total_loss += float(criterion(logits, labels)) * len(labels)
                for actual, predicted in zip(labels.cpu().tolist(), logits.argmax(dim=1).cpu().tolist()):
                    matrix[actual][predicted] += 1
        result = metrics(matrix)
        result["classBalancedLoss"] = total_loss / result["n"]
        return result

    best, stale, history = -1.0, 0, []
    optimizer, previous_phase = None, None
    started = time.monotonic()
    checkpoint = output / "best_model.pt"
    for epoch in range(args.epochs):
        phase = "head" if epoch < args.head_epochs else "finetune"
        if phase != previous_phase:
            optimizer = configure(phase)
            previous_phase = phase
            stale = 0
        model.train()
        # Frozen stages' running batch-normalization statistics must stay frozen too.
        final_stage = ("layer4",) if args.architecture == "resnet18" else ("features.7", "features.8")
        for name, module in model.named_modules():
            if isinstance(module, torch.nn.modules.batchnorm._BatchNorm) and (phase == "head" or (not args.full_finetune and not name.startswith(final_stage))):
                module.eval()
        train_loss = 0.0
        for images, labels in loaders["train"]:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(images), labels)
            loss.backward()
            optimizer.step()
            train_loss += float(loss.detach()) * len(labels)
        validation = assess(loaders["val"])
        score = validation["macroF1RepresentedClasses"]
        entry = {"epoch": epoch + 1, "phase": phase, "trainClassBalancedLoss": train_loss / len(splits["train"]), "validationMacroF1": score, "validationAccuracy": validation["accuracy"], "elapsedSeconds": time.monotonic() - started}
        history.append(entry)
        print(json.dumps(entry), flush=True)
        if score > best:
            best, stale = score, 0
            torch.save({key: value.detach().cpu() for key, value in model.state_dict().items()}, checkpoint)
            (output / "selected-validation.json").write_text(json.dumps({"epoch": epoch + 1, "metrics": validation}, indent=2), encoding="utf-8")
        else:
            stale += 1
        (output / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
        if phase == "finetune" and stale >= args.patience:
            break
    model.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    # Exactly one test evaluation after every model/epoch decision is frozen.
    test_metrics = None if args.skip_test else assess(loaders["test"])
    majority = max(range(len(LABELS)), key=lambda i: counts[LABELS[i]])
    matrix = [[0] * len(LABELS) for _ in LABELS]
    for row in ([] if args.skip_test else splits["test"]):
        matrix[LABELS.index(row["label"])][majority] += 1
    result = {"test": test_metrics, "majorityClassBaseline": None if args.skip_test else metrics(matrix), "majorityClassSelectedFromTraining": LABELS[majority], "testEvaluations": 0 if args.skip_test else 1, "limitation": "Same-source heuristic grouped TrashNet holdout; not proof of physical-object independence or Indian real-world disposal accuracy. No calibration or OOD evaluation."}
    (output / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    dataset_provenance = Path(args.manifest).resolve().parent / "provenance.json"
    configuration = {"architecture": args.architecture, "checkpoint": "best_model.pt", "baseWeights": "IMAGENET1K_V1", "labels": list(LABELS), "inputSize": 224, "resizeSize": 256, "normalization": {"mean": [.485, .456, .406], "std": [.229, .224, .225]}, "arguments": vars(args), "manifestSha256": manifest_digest(rows), "datasetProvenance": json.loads(dataset_provenance.read_text(encoding="utf-8")) if dataset_provenance.is_file() else None, "device": device, "gpu": gpu, "cpuAvailableMemoryBeforeRun": cpu_memory, "batchSize": batch_size, "cpuThreads": 2, "versions": {"python": platform.python_version(), "torch": str(torch.__version__), "torchvision": str(torchvision.__version__), "numpy": str(np.__version__)}, "elapsedSeconds": time.monotonic() - started, "testUsedForSelection": False, "trainingAugmentationOnly": True, "initialCheckpointSha256": initial_checkpoint_sha}
    (output / "training-run.json").write_text(json.dumps(configuration, indent=2), encoding="utf-8")
    (output / "config.json").write_text(json.dumps({key: configuration[key] for key in ("architecture", "checkpoint", "baseWeights", "labels", "inputSize", "resizeSize", "normalization")}, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(output), "testEvaluations": 0 if args.skip_test else 1, "validation_macro_f1": best}), flush=True)


if __name__ == "__main__":
    main()
