"""Download a commit-pinned TrashNet archive, validate images, and group splits.

Grouping detects exact/near visual duplicates; physical-object independence is
not established because the source dataset does not supply physical object IDs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import stat
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

COMMIT = "c536e5eeb7399d1a8912118e7447f8493c9d3413"
URL = f"https://raw.githubusercontent.com/garythung/trashnet/{COMMIT}/data/dataset-resized.zip"
LABELS = ("cardboard", "glass", "metal", "paper", "plastic", "trash")
MAX_ARCHIVE = 64 * 1024 * 1024
MAX_UNCOMPRESSED = 512 * 1024 * 1024


def download_archive(destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".partial")
    try:
        with urllib.request.urlopen(URL, timeout=30) as response, temporary.open("wb") as output:
            total = 0
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_ARCHIVE:
                    raise ValueError("Archive exceeds the 64 MiB download limit")
                output.write(chunk)
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()


def validate_member(info):
    name = info.filename
    if "\\" in name or ":" in name or "\x00" in name:
        raise ValueError("Unsafe archive member name")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Archive path traversal rejected")
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        raise ValueError("Archive symlinks are not allowed")
    if info.file_size > 20 * 1024 * 1024:
        raise ValueError("Archive member exceeds 20 MiB limit")
    if info.file_size > 1024 * 1024 and info.file_size / max(1, info.compress_size) > 200:
        raise ValueError("Suspicious archive compression ratio")
    return path


def extract_images(archive, destination):
    from PIL import Image
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    records, names = [], set()
    with zipfile.ZipFile(archive) as bundle:
        infos = bundle.infolist()
        if len(infos) > 5000 or sum(i.file_size for i in infos) > MAX_UNCOMPRESSED:
            raise ValueError("Archive entry/uncompressed-size limit exceeded")
        for info in infos:
            member = validate_member(info)
            # macOS AppleDouble resource forks are metadata, not image samples.
            if "__MACOSX" in member.parts or member.name.startswith("._"):
                continue
            if info.is_dir() or member.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            label = member.parent.name
            if label not in LABELS:
                continue
            key = (label, member.name)
            if key in names:
                raise ValueError("Repeated image destination in archive")
            names.add(key)
            target = destination / label / member.name
            if not target.resolve().is_relative_to(destination):
                raise ValueError("Image destination escaped extraction directory")
            payload = bundle.read(info)
            import io
            with Image.open(io.BytesIO(payload)) as image:
                if image.width * image.height > 20_000_000:
                    raise ValueError("Image pixel count exceeds 20 megapixels")
                image.verify()
            with Image.open(io.BytesIO(payload)) as image:
                rgb_thumbnail = tuple(image.convert("RGB").resize((16, 16)).tobytes())
                small = image.convert("L").resize((9, 8))
                pixels = small.tobytes()
                difference_hash = 0
                for y in range(8):
                    for x in range(8):
                        difference_hash = (difference_hash << 1) | int(pixels[y * 9 + x] > pixels[y * 9 + x + 1])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
            records.append({"path": target, "label": label, "sha256": hashlib.sha256(payload).hexdigest(), "dhash": difference_hash, "rgb_thumbnail": rgb_thumbnail})
    if set(r["label"] for r in records) != set(LABELS):
        raise ValueError("Expected valid images from all six TrashNet classes")
    return records


def group_duplicates(records, distance=3):
    if not 0 <= distance <= 8:
        raise ValueError("Near-duplicate distance must be between 0 and 8")
    parent = list(range(len(records)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)
    for i, row in enumerate(records):
        for j in range(i):
            other = records[j]
            exact = row["sha256"] == other["sha256"]
            close_hash = row["label"] == other["label"] and (row["dhash"] ^ other["dhash"]).bit_count() <= distance
            thumbnails_close = close_hash and sum(abs(a-b) for a, b in zip(row["rgb_thumbnail"], other["rgb_thumbnail"])) / (255 * len(row["rgb_thumbnail"])) <= .04
            if exact or thumbnails_close:
                union(i, j)
    groups = defaultdict(list)
    for i, row in enumerate(records):
        groups[find(i)].append(row)
    return list(groups.values())


def split_groups(groups, seed=42):
    fractions = {"train": .6, "val": .2, "test": .2}
    totals = Counter(row["label"] for group in groups for row in group)
    if any(sum(any(r["label"] == label for r in g) for g in groups) < 3 for label in totals):
        raise ValueError("Too few independent heuristic groups for three splits in at least one class")
    counts = {split: Counter() for split in fractions}
    shuffled = list(groups)
    random.Random(seed).shuffle(shuffled)
    shuffled.sort(key=len, reverse=True)
    assignments = []
    for index, group in enumerate(shuffled):
        group_counts = Counter(r["label"] for r in group)
        def cost(split):
            total = 0.0
            for label, amount in group_counts.items():
                target = totals[label] * fractions[split]
                before = counts[split][label] - target
                total += ((before + amount) ** 2 - before ** 2) / max(1, target)
            return total
        split = min(fractions, key=cost)
        counts[split].update(group_counts)
        group_id = f"visual-group-{index:05d}"
        assignments.extend({**row, "split": split, "item_id": group_id} for row in group)
    for split in fractions:
        if set(counts[split]) != set(totals):
            raise ValueError("Grouped split lost a class; review grouping before training")
    return assignments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/trashnet")
    parser.add_argument("--archive", help="Use an existing archive instead of downloading")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--near-distance", type=int, default=3)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    archive = Path(args.archive).resolve() if args.archive else output / "dataset-resized.zip"
    if not args.archive:
        download_archive(archive)
    if archive.stat().st_size > MAX_ARCHIVE:
        raise ValueError("Archive exceeds 64 MiB limit")
    records = extract_images(archive, output / "images")
    groups = group_duplicates(records, args.near_distance)
    assignments = split_groups(groups, args.seed)
    manifest = output / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "label", "split", "item_id"])
        writer.writeheader()
        for row in sorted(assignments, key=lambda r: str(r["path"])):
            writer.writerow({"path": row["path"].relative_to(output).as_posix(), **{key: row[key] for key in ("label", "split", "item_id")}})
    provenance = {"source": URL, "source_commit": COMMIT, "license": "MIT", "license_source": "https://github.com/garythung/trashnet/blob/master/LICENSE", "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "seed": args.seed, "split_fractions": {"train": .6, "val": .2, "test": .2}, "images": len(records), "expected_original_dataset_images": 2527, "uses_huggingface_5054_row_variant": False, "visual_groups": len(groups), "near_duplicate_method": f"Exact byte SHA-256 across labels; otherwise same label + 64-bit difference hash Hamming distance <= {args.near_distance} + normalized RGB 16x16 thumbnail MAE <=0.04; transitive union", "largest_visual_group": max(map(len, groups)), "split_counts": {split: dict(Counter(r["label"] for r in assignments if r["split"] == split)) for split in ("train", "val", "test")}, "limitations": "Heuristic visual groups, not known physical objects. Domain is isolated objects on a white background. Review large/cross-label groups. Independent local captures remain required.", "cross_label_groups": sum(len({r["label"] for r in g}) > 1 for g in groups)}
    (output / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    print(f"Prepared {len(records)} images in {len(groups)} heuristic groups. Manifest: {manifest}")


if __name__ == "__main__":
    main()
