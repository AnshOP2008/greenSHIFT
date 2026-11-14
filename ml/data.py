"""Shared manifest checks: fixed splits, item grouping, and exact duplicate leakage."""
import csv
import hashlib
from pathlib import Path

LABELS = ("cardboard", "glass", "metal", "paper", "plastic", "trash")


def load_manifest(filename):
    manifest = Path(filename).resolve()
    with manifest.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("Manifest is empty")
    groups, hashes, paths = {}, {}, set()
    result = []
    for row in rows:
        if not {"path", "label", "split", "item_id"}.issubset(row):
            raise ValueError("Required columns: path,label,split,item_id")
        if row["label"] not in LABELS or row["split"] not in {"train", "val", "test"}:
            raise ValueError("Unknown label or split")
        if not row["item_id"].strip():
            raise ValueError("Every image requires a physical-item grouping ID")
        path = (manifest.parent / row["path"]).resolve()
        if path in paths:
            raise ValueError("Duplicate image path in manifest")
        paths.add(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        for key, table in ((row["item_id"], groups), (digest, hashes)):
            previous = table.setdefault(key, row["split"])
            if previous != row["split"]:
                raise ValueError("Item group or exact image duplicate crosses splits")
        result.append({**row, "path": str(path), "sha256": digest})
    return result


def manifest_digest(rows):
    content = "\n".join(f"{r['sha256']},{r['label']},{r['split']},{r['item_id']}" for r in rows)
    return hashlib.sha256(content.encode()).hexdigest()

