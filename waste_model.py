"""Optional local waste classifier. Inference never downloads weights or guesses.

Enable only after running ml/setup_model.py and installing requirements-ml.txt.
All scores are uncalibrated closed-set softmax scores, not correctness probabilities.
"""
from __future__ import annotations

import io
import hashlib
import math
import json
import os
import threading
from pathlib import Path

MODEL_ID = "prithivMLmods/Trash-Net"
MODEL_DIRECTORY = Path(__file__).resolve().parent / "models" / "trash-net"
LABELS = ("cardboard", "glass", "metal", "paper", "plastic", "trash")
MANUAL_MATERIALS = list(LABELS) + ["organic", "electronic", "battery", "sanitary", "mixed", "special-care", "unknown"]
SOURCES = [
    {"title": "India Ministry of Environment: SWM Rules 2026, four-stream segregation", "url": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2246814&lang=1&reg=6"},
    {"title": "CPCB Solid Waste Management portal", "url": "https://swm.cpcb.gov.in/"},
]
_engine = None
_engine_lock = threading.Lock()
_inference_lock = threading.Lock()


def guidance(material: str, contaminated: bool = False) -> dict:
    """Conservative national baseline; local collector acceptance still required."""
    material = str(material).lower().strip()
    if material not in MANUAL_MATERIALS:
        material = "unknown"
    base = {
        "cardboard": ("Dry waste — confirm local recycling acceptance", ["Keep clean cardboard dry and separate it from wet waste.", "Flatten it if your collector accepts cardboard."]),
        "paper": ("Dry waste — confirm local recycling acceptance", ["Keep clean paper dry and separate it from wet waste.", "Coated, laminated, or food-soiled paper needs a collector-specific decision."]),
        "plastic": ("Dry waste — acceptance depends on item and local collector", ["Separate plastic from wet waste; identify any material marking if present.", "A plastic appearance alone cannot establish recyclability or polymer type.", "Empty contents without handling hazardous residues; confirm preparation with the collector."]),
        "metal": ("Dry waste — inspect contents before handling", ["Keep empty, ordinary metal packaging separate from wet waste.", "Paint, chemical, pressurised, or sharp items need special handling; do not puncture containers."]),
        "glass": ("Dry waste — handle carefully", ["Keep ordinary glass packaging separate from wet waste.", "Do not handle broken glass with bare hands; confirm safe packaging with your collector.", "Bulbs, mirrors, and chemical containers are not interchangeable with ordinary glass bottles."]),
        "organic": ("Wet waste", ["Keep food and kitchen waste separate from dry, sanitary, and special care waste.", "Use your local wet-waste collection or an appropriate existing composting system."]),
        "electronic": ("Separate collection — e-waste", ["Keep electronics out of ordinary mixed waste.", "Use a manufacturer take-back channel or an authorised e-waste collection service; verify acceptance first."]),
        "battery": ("Special care / dedicated battery collection", ["Keep batteries separate from ordinary wet and dry waste.", "Do not puncture, burn, or dismantle batteries. Use an authorised dedicated collection channel."]),
        "sanitary": ("Sanitary waste — separate stream", ["Keep sanitary waste separate from wet, dry, and special care waste.", "Follow your local body's wrapping and collection instructions."]),
        "mixed": ("Mixed materials — collector confirmation required", ["A single material suggestion cannot describe all components of this item.", "Check each component and local acceptance; do not assume the assembled package is recyclable.", "Only separate components if this can be done safely without handling sharp or hazardous contents."]),
        "special-care": ("Special care — separate collection route", ["Keep this item separate from ordinary wet and dry waste until its contents and collection route are confirmed.", "Do not puncture, burn, dismantle, or mix unknown chemical or pressurised containers.", "Use the producer's handling information and your local body's designated collection instructions; a photograph cannot establish safe handling."]),
        "trash": ("Needs clarification", ["This broad model label does not establish the correct disposal stream.", "Identify whether the item is wet, dry, sanitary, or special care waste before disposal."]),
        "unknown": ("Needs clarification", ["Do not assume the item is recyclable.", "Identify contents and material or ask your local collector before selecting a disposal stream."]),
    }
    stream, advice = base[material]
    if contaminated and material in {"paper", "cardboard", "plastic", "metal", "glass"}:
        advice = ["Contamination can change acceptance. Keep this item separate until your collector confirms the route."] + advice
    return {
        "material": material, "stream": stream, "advice": advice,
        "sources": SOURCES, "localRuleStatus": "National baseline only; local acceptance not verified",
        "needsClarification": material in {"trash", "unknown", "mixed", "special-care"} or contaminated,
    }


def _unavailable(message: str) -> dict:
    return {
        "available": False, "material": None, "alternatives": [],
        "needsClarification": True, "questions": ["Can you identify the material manually?"],
        "advice": ["Image recognition is unavailable. Choose a material to receive general sorting guidance."],
        "manualMaterials": MANUAL_MATERIALS, "sources": SOURCES,
        "scoreType": "uncalibrated model score", "model": None, "message": message,
    }


def _read_record(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, UnicodeError):
        return {}


def _public_metrics(value: object) -> dict | None:
    if not isinstance(value, dict):
        return None
    n, accuracy, macro = value.get("n"), value.get("accuracy"), value.get("macroF1RepresentedClasses")
    if type(n) is not int or n <= 0:
        return None
    if any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1 for x in (accuracy, macro)):
        return None
    classes = value.get("perClass")
    if not isinstance(classes, dict) or not classes or not set(classes).issubset(LABELS):
        return None
    supports = [row.get("support") if isinstance(row, dict) else None for row in classes.values()]
    if any(type(x) is not int or x < 0 for x in supports) or sum(supports) != n:
        return None
    represented = sum(x > 0 for x in supports)
    return {"n": n, "accuracy": accuracy, "macroF1RepresentedClasses": macro, "representedClasses": represented}


def status() -> dict:
    """Read minimal checkpoint-bound evidence without importing/loading an ML engine."""
    directory = Path(os.environ.get("GREENSHIFT_MODEL_PATH", str(MODEL_DIRECTORY)))
    config = _read_record(directory / "config.json")
    architecture = config.get("architecture")
    transfer = isinstance(architecture, str) and architecture in {"resnet18", "efficientnet_b0"}
    result = {"enabled": os.environ.get("GREENSHIFT_ENABLE_ML") == "1",
              "filesPresent": bool(config),
              "model": f"greenshift/{architecture}-transfer" if transfer else MODEL_ID,
              "evaluations": [],
              "notice": "Experimental recognition. Test metrics are not a probability that your photo is correct or a user-photo pilot; verify material and handling yourself."}
    # Only the supported transfer bundle has a defined checkpoint binding here.
    if not transfer or config.get("checkpoint", "best_model.pt") != "best_model.pt":
        return result
    try:
        digest = hashlib.sha256()
        with (directory / "best_model.pt").open("rb") as checkpoint:
            for block in iter(lambda: checkpoint.read(1024 * 1024), b""):
                digest.update(block)
        checkpoint_hash = digest.hexdigest()
    except OSError:
        return result
    for filename, kind, key in [("evaluation.json", "same-source holdout", "test"),
                                 ("external-evaluation.json", "source-distinct external", "supportedClassMetrics"),
                                 ("phone-evaluation.json", "whole-photo convenience holdout", "supportedClassMetrics")]:
        record = _read_record(directory / filename)
        selection = record.get("frozenSelection")
        recorded_hash = (selection.get("checkpointSha256") if isinstance(selection, dict) else None) if key == "test" else record.get("checkpointSha256")
        if recorded_hash != checkpoint_hash:
            continue
        metrics = _public_metrics(record.get(key))
        if metrics:
            result["evaluations"].append({"kind": kind, **metrics})
    return result


def _load_engine():
    global _engine
    if _engine is not None:
        return _engine
    with _engine_lock:
        if _engine is not None:
            return _engine
        import torch
        directory = os.environ.get("GREENSHIFT_MODEL_PATH", str(MODEL_DIRECTORY))
        path = Path(directory)
        config = json.loads((path / "config.json").read_text(encoding="utf-8"))
        if config.get("architecture") in {"resnet18", "efficientnet_b0"}:
            from torchvision import transforms
            from torchvision.models import resnet18, efficientnet_b0
            labels = config.get("labels", [])
            if len(labels) != 6 or set(labels) != set(LABELS):
                raise ValueError("Transfer model material mapping is incompatible")
            checkpoint = config.get("checkpoint", "best_model.pt")
            if checkpoint != "best_model.pt":
                raise ValueError("Unexpected transfer checkpoint filename")
            if config["architecture"] == "resnet18":
                model = resnet18(weights=None)
                model.fc = torch.nn.Linear(model.fc.in_features, 6)
            else:
                model = efficientnet_b0(weights=None)
                model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, 6)
            model.load_state_dict(torch.load(path / checkpoint, map_location="cpu", weights_only=True))
            normalization = config.get("normalization", {})
            if config.get("inputSize") != 224 or config.get("resizeSize") != 256 or normalization.get("mean") != [.485, .456, .406] or normalization.get("std") != [.229, .224, .225]:
                raise ValueError("Unexpected transfer preprocessing configuration")
            transform = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(), transforms.Normalize(mean=normalization["mean"], std=normalization["std"])])
            torch.set_num_threads(2)
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model.to(device).eval()
            _engine = (torch, ("torchvision", transform, labels, config["architecture"]), model, device)
            return _engine
        from transformers import AutoImageProcessor, AutoModelForImageClassification
        processor = AutoImageProcessor.from_pretrained(directory, local_files_only=True, trust_remote_code=False)
        model = AutoModelForImageClassification.from_pretrained(directory, local_files_only=True, trust_remote_code=False, use_safetensors=True)
        torch.set_num_threads(min(2, max(1, int(os.environ.get("GREENSHIFT_CPU_THREADS", "2")))))
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model.to(device).eval()
        if len(model.config.id2label) != 6:
            raise ValueError("Expected the documented six-class Trash-Net model")
        configured = [str(model.config.id2label.get(i, model.config.id2label.get(str(i), ""))).lower().strip() for i in range(6)]
        if set(configured) != set(LABELS):
            raise ValueError("Model label mapping is incompatible with documented material guidance")
        _engine = (torch, processor, model, device)
        return _engine


def classify(image_bytes: bytes) -> dict:
    """Classify a verified image only if the explicitly enabled model exists locally."""
    if not isinstance(image_bytes, bytes) or not image_bytes:
        return _unavailable("No image was supplied.")
    if len(image_bytes) > 5 * 1024 * 1024:
        return _unavailable("Image exceeds the 5 MB limit.")
    if os.environ.get("GREENSHIFT_ENABLE_ML") != "1":
        return _unavailable("Local image model is not enabled. Manual sorting guidance remains available.")
    try:
        from PIL import Image, ImageOps
        with Image.open(io.BytesIO(image_bytes)) as source:
            if source.width * source.height > 20_000_000:
                return _unavailable("Image dimensions exceed the 20 megapixel limit.")
            image = ImageOps.exif_transpose(source).convert("RGB")
        torch, processor, model, device = _load_engine()
        with _inference_lock, torch.inference_mode():
            if isinstance(processor, tuple):
                inputs = processor[1](image).unsqueeze(0).to(device)
                logits = model(inputs)[0]
                configured = processor[2]
            else:
                inputs = processor(images=image, return_tensors="pt").to(device)
                logits = model(**inputs).logits[0]
                configured = [str(model.config.id2label.get(i, model.config.id2label.get(str(i), ""))).lower().strip() for i in range(6)]
            scores = torch.softmax(logits, dim=-1).cpu().tolist()
        ordered = sorted(zip(configured, scores), key=lambda item: item[1], reverse=True)
        winner, best = ordered[0]
        # An unvalidated abstention heuristic, deliberately not a calibrated confidence test.
        ambiguous = best < 0.65 or best - ordered[1][1] < 0.15 or winner == "trash"
        result = guidance(winner)
        result.update({
            "available": True, "model": f"greenshift/{processor[3]}-transfer" if isinstance(processor, tuple) else MODEL_ID, "message": "Experimental material suggestion; confirm item and contents before disposal.",
            "alternatives": [{"material": label, "score": round(float(score), 5)} for label, score in ordered[:3]],
            "scoreType": "uncalibrated closed-set softmax score, not probability of correctness",
            "needsClarification": True,
            "ambiguous": ambiguous,
            "questions": ["Does the suggested material match your item?", "Does it contain food, chemicals, batteries, or multiple materials?"],
            "limitations": "Six classes only; cannot reliably reject all unseen objects or determine contamination, legality, recyclability, or chemical contents.",
        })
        return result
    except (ImportError, OSError, ValueError, RuntimeError, KeyError):
        return _unavailable("Local model could not run. Install optional dependencies and download the documented model before enabling image recognition.")

