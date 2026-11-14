"""Prepare a frozen, source-distinct TACO crop benchmark; never use for training.

Photo rights are verified from each original Flickr page's ImageObject JSON-LD.
Only explicit CC BY/CC BY-SA/CC0 licenses permit these derived crops. Unknown
licenses, NC, and ND are excluded. Preserve the resulting attribution manifest.
"""
import argparse
from collections import defaultdict, Counter
from datetime import datetime, timezone
import hashlib
import html as html_module
import io
import json
from pathlib import Path
import random
import re
import urllib.request

COMMIT = "70479ad9adc3da971a8ae75ac97eb1026910eec7"
ANNOTATIONS = f"https://raw.githubusercontent.com/pedropro/TACO/{COMMIT}/data/annotations.json"
MAPPING = {
    "Corrugated carton": "cardboard", "Egg carton": "cardboard", "Other carton": "cardboard",
    "Glass bottle": "glass", "Glass jar": "glass", "Glass cup": "glass", "Broken glass": "glass",
    "Drink can": "metal", "Food Can": "metal", "Metal bottle cap": "metal", "Aluminium foil": "metal", "Scrap metal": "metal", "Metal lid": "metal", "Pop tab": "metal",
    "Normal paper": "paper", "Magazine paper": "paper", "Wrapping paper": "paper", "Paper bag": "paper",
    "Clear plastic bottle": "plastic", "Other plastic bottle": "plastic", "Disposable plastic cup": "plastic", "Plastic film": "plastic", "Plastic bottle cap": "plastic", "Plastic lid": "plastic", "Plastic straw": "plastic", "Plastic utensils": "plastic",
    "Battery": "battery",
}


def fetch(url, maximum):
    request = urllib.request.Request(url, headers={"User-Agent": "greenshift-research-benchmark/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        content = response.read(maximum + 1)
    if len(content) > maximum:
        raise ValueError("Download exceeds research size bound")
    return content


def photo_rights(html):
    title = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]*)"', html)
    for raw in re.findall(r'<script[^>]+type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script>', html, re.S | re.I):
        parsed = json.loads(raw)
        objects = parsed if isinstance(parsed, list) else parsed.get("@graph", [parsed])
        for obj in objects:
            if obj.get("@type") != "ImageObject":
                continue
            license_url = obj.get("license", "")
            if not re.fullmatch(r'https://creativecommons.org/(?:licenses/(?:by|by-sa)/(?:2.0|2.5|3.0|4.0)|publicdomain/zero/1.0)/', license_url):
                raise ValueError("Photo license does not permit selected derivative benchmark policy")
            author = obj.get("author", {})
            if not author.get("name") or not obj.get("acquireLicensePage"):
                raise ValueError("Photo lacks attribution information")
            return {"license": license_url, "author": author, "sourcePage": obj["acquireLicensePage"], "contentUrl": obj["contentUrl"], "title": obj.get("name") or (html_module.unescape(title[1]) if title else "TACO litter photograph")}
    raise ValueError("No verified ImageObject license found")


def read_exclusions(paths):
    """Exclude consumed source images before candidate selection, with provenance."""
    image_ids, source_hashes, provenance = set(), set(), []
    for path in paths:
        payload = Path(path).read_bytes()
        previous = json.loads(payload)
        if previous.get("sourceCommit") != COMMIT or not isinstance(previous.get("records"), list):
            raise ValueError("Exclusion manifest must use the same pinned TACO annotations")
        for record in previous["records"]:
            if not isinstance(record.get("imageId"), int):
                raise ValueError("Exclusion record lacks a valid source image ID")
            image_ids.add(record["imageId"])
            if record.get("sourceImageSha256"):
                source_hashes.add(record["sourceImageSha256"])
        provenance.append({"manifestSha256": hashlib.sha256(payload).hexdigest(), "recordCount": len(previous["records"])})
    return image_ids, source_hashes, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/taco-benchmark")
    parser.add_argument("--per-class", type=int, default=8)
    parser.add_argument("--seed", type=int, default=20261114)
    parser.add_argument("--exclude-manifest", action="append", default=[], help="Consumed benchmark manifest; excludes all its source IDs before sampling (repeatable)")
    args = parser.parse_args()
    if args.per_class < 1:
        parser.error("--per-class must be positive")
    excluded_ids, excluded_hashes, exclusion_provenance = read_exclusions(args.exclude_manifest)
    from PIL import Image
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    if (output / "manifest.json").exists():
        raise ValueError("Benchmark already frozen; use it without resampling")
    annotation_file = output / "annotations.json"
    payload = annotation_file.read_bytes() if annotation_file.exists() else fetch(ANNOTATIONS, 8 * 1024 * 1024)
    annotation_file.write_bytes(payload)
    data = json.loads(payload)
    images = {i["id"]: i for i in data["images"]}
    categories = {c["id"]: c["name"] for c in data["categories"]}
    candidates = defaultdict(list)
    for a in data["annotations"]:
        if a["image_id"] in excluded_ids:
            continue
        name = categories[a["category_id"]]
        if name not in MAPPING:
            continue
        image = images[a["image_id"]]
        x, y, w, h = a["bbox"]
        if min(w, h) < 32 or w*h/(image["width"]*image["height"]) < .015:
            continue
        candidates[MAPPING[name]].append((a, image, name))
    rng = random.Random(args.seed)
    for values in candidates.values():
        rng.shuffle(values)
    records, failures, used = [], [], set()
    for label in ["paper", "cardboard", "glass", "metal", "plastic", "battery"]:
        count = 0
        target = 4 if label == "battery" else args.per_class
        for a, image, category in candidates[label]:
            if count >= target:
                break
            if image["id"] in used:
                continue
            try:
                photo_id = Path(image["flickr_url"]).stem
                if not photo_id.isdigit():
                    raise ValueError("Not a Flickr numeric source image")
                html = fetch(f"https://www.flickr.com/photo.gne?id={photo_id}", 2 * 1024 * 1024)
                rights = photo_rights(html.decode())
                source_url = rights["contentUrl"]
                content = fetch(source_url, 12 * 1024 * 1024)
                if hashlib.sha256(content).hexdigest() in excluded_hashes:
                    raise ValueError("Source image bytes overlap a consumed benchmark")
                with Image.open(io.BytesIO(content)) as source:
                    source = source.convert("RGB")
                    x, y, w, h = a["bbox"]
                    # Tight object boxes plus 10% context; no ground-truth segmentation masking.
                    box = (max(0,(x-w*.1)*source.width/image["width"]), max(0,(y-h*.1)*source.height/image["height"]), min(source.width,(x+w*1.1)*source.width/image["width"]), min(source.height,(y+h*1.1)*source.height/image["height"]))
                    crop = source.crop(tuple(round(v) for v in box))
                    if min(crop.size) < 16:
                        raise ValueError("Resized crop too small")
                    name = f"{label}-{image['id']}-{a['id']}.jpg"
                    (output / "crops").mkdir(exist_ok=True)
                    crop.save(output / "crops" / name, quality=95)
                record = {"path": "crops/"+name, "label": label, "tacoCategory": category, "imageId": image["id"], "annotationId": a["id"], "originalBBox": a["bbox"], "sourceUrl": source_url, "sourceImageSha256": hashlib.sha256(content).hexdigest(), "sha256": hashlib.sha256((output / "crops" / name).read_bytes()).hexdigest(), "rights": rights, "licenseEvidenceSha256": hashlib.sha256(html).hexdigest(), "changes": "TACO object bounding-box crop with 10% padding; RGB JPEG conversion; original source resized by Flickr provider"}
                records.append(record); used.add(image["id"]); count += 1
                print(json.dumps({"downloaded": len(records), "label": label, "imageId": image["id"]}), flush=True)
            except Exception as error:
                failures.append({"imageId": image["id"], "label": label, "reason": str(error)})
                print(json.dumps({"excluded": image["id"], "reason": str(error)}), flush=True)
        print(f"{label}: {count}/{target}", flush=True)
    manifest = {"source": "TACO (Proenca and Simoes), source-distinct object crops", "sourceCommit": COMMIT, "annotationUrl": ANNOTATIONS, "annotationSha256": hashlib.sha256(payload).hexdigest(), "preparedAt": datetime.now(timezone.utc).isoformat(), "seed": args.seed, "excludedSourceImageIds": sorted(excluded_ids), "mapping": MAPPING, "records": records, "counts": dict(Counter(r["label"] for r in records)), "downloadFailures": failures, "selection": "Seeded annotation order, one crop per distinct source image globally, no model output consulted. Minimum bbox side 32 original pixels and area 1.5% of original image. License/availability exclusions recorded.", "limitations": "Small convenience benchmark, source image independence does not prove distinct physical objects. Object boxes supplied by ground truth, not detector output. No user-photo pilot, no location representativeness, no comprehensive ambiguity/contamination/OOD benchmark. Battery included only if actually annotated and licensed."}
    manifest["excludedSourceImageIds"] = sorted(excluded_ids)
    manifest["exclusionManifests"] = exclusion_provenance
    manifest["evaluationStatus"] = "Frozen preparation only; no model predictions consulted"
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest["counts"]), flush=True)


if __name__ == "__main__":
    main()
