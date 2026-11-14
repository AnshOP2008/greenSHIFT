"""Bounded commit-pinned RealWaste research preparation; no training or metrics.

Creator says CC BY-NC-SA 4.0; UCI lists CC BY 4.0. Preserve both records and
restrict this development round to private noncommercial research pending review
before distributing images or newly trained weights. Existing v1 audits remain
consumed. Final test consists ONLY of newly frozen RealWaste groups.
"""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import urllib.request
import zipfile

from data import load_manifest
from prepare_trashnet import validate_member, group_duplicates, split_groups

COMMIT = "156e8e9154eeb163df30fcfd767f55b19633bb06"
URL = f"https://codeload.github.com/sam-single/realwaste/zip/{COMMIT}"
README = f"https://raw.githubusercontent.com/sam-single/realwaste/{COMMIT}/README.md"
MAPPING = {"Cardboard":"cardboard", "Glass":"glass", "Metal":"metal", "Paper":"paper", "Plastic":"plastic", "Miscellaneous Trash":"trash"}
MAX_DOWNLOAD = 800 * 1024**2


def download(destination):
    temporary = destination.with_suffix(".partial")
    try:
        request = urllib.request.Request(URL, headers={"User-Agent":"greenshift-research/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response, temporary.open("wb") as output:
            size = 0
            while chunk := response.read(1024**2):
                size += len(chunk)
                if size > MAX_DOWNLOAD:
                    raise ValueError("Archive exceeds 800MiB bound")
                output.write(chunk)
                if size % (64 * 1024**2) == 0:
                    print(json.dumps({"downloadedMiB":size // 1024**2}), flush=True)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def describe(path, label):
    from PIL import Image
    payload = Path(path).read_bytes()
    with Image.open(io.BytesIO(payload)) as image:
        if image.width * image.height > 20_000_000:
            raise ValueError("Oversized image")
        image.verify()
    with Image.open(io.BytesIO(payload)) as image:
        rgb = tuple(image.convert("RGB").resize((16,16)).tobytes())
        pixels = image.convert("L").resize((9,8)).tobytes()
        dhash = 0
        for y in range(8):
            for x in range(8):
                dhash = (dhash << 1) | int(pixels[y*9+x] > pixels[y*9+x+1])
    return {"path":Path(path).resolve(),"label":label,"sha256":hashlib.sha256(payload).hexdigest(),"dhash":dhash,"rgb_thumbnail":rgb}


def extract(archive, destination):
    records, ignored, seen = [], Counter(), set()
    destination = destination.resolve()
    with zipfile.ZipFile(archive) as bundle:
        files = bundle.infolist()
        if len(files) > 6000 or sum(f.file_size for f in files) > 2 * 1024**3:
            raise ValueError("Too many entries or >2GiB uncompressed")
        for entry in files:
            member = validate_member(entry)
            if entry.is_dir() or member.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            if member.parent.name not in MAPPING:
                ignored[member.parent.name] += 1
                continue
            label = MAPPING[member.parent.name]
            key = (label,member.name)
            if key in seen:
                raise ValueError("Duplicate image destination")
            seen.add(key)
            target = destination / label / member.name
            if not target.resolve().is_relative_to(destination):
                raise ValueError("Path escaped dataset directory")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(bundle.read(entry))
            records.append(describe(target,label))
    if set(r["label"] for r in records) != set(MAPPING.values()):
        raise ValueError("Missing six-class source materials")
    return records, dict(ignored)


def write_manifest(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream,fieldnames=["path","label","split","item_id","source"])
        writer.writeheader()
        for row in sorted(rows,key=lambda r:str(r["path"])):
            writer.writerow({"path":os.path.relpath(row["path"],path.parent).replace("\\","/"), **{key:row[key] for key in ("label","split","item_id","source")}})


def trashnet_training_rows(original_records):
    return [{**r,"split":"train","item_id":"trashnet-"+r["oldGroup"]}
            for r in original_records if r["oldSplit"] == "train"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/realwaste-development")
    parser.add_argument("--trashnet-manifest", required=True)
    parser.add_argument("--archive")
    parser.add_argument("--archive-source", choices=["github-pinned", "uci"], default="github-pinned", help="Record true archive origin; UCI bytes are not claimed as commit-pinned")
    parser.add_argument("--seed",type=int,default=20261115)
    args = parser.parse_args()
    if args.archive_source == "uci" and not args.archive:
        parser.error("Download official UCI archive separately and pass --archive")
    output = Path(args.output).resolve(); output.mkdir(parents=True,exist_ok=True)
    if (output/"combined-manifest.csv").exists():
        raise ValueError("Frozen dataset already exists; preserve it")
    archive = Path(args.archive).resolve() if args.archive else output/"realwaste.zip"
    if not archive.exists():
        download(archive)
    if archive.stat().st_size > MAX_DOWNLOAD:
        raise ValueError("Archive exceeds size limit")
    records, ignored = extract(archive,output/"images")
    original = load_manifest(args.trashnet_manifest)
    original_records = [{**describe(r["path"],r["label"]),"source":"trashnet","oldSplit":r["split"],"oldGroup":r["item_id"]} for r in original]
    records = [{**r,"source":"realwaste"} for r in records]
    # Audit near/exact duplicates across both datasets BEFORE splitting. Exclude
    # every RealWaste group connected to any original image, including oldtest.
    audited = group_duplicates(records+original_records)
    eligible_groups = [g for g in audited if all(r["source"] == "realwaste" for r in g)]
    excluded = [r for g in audited if any(r["source"] == "trashnet" for r in g) for r in g if r["source"] == "realwaste"]
    assignments = split_groups(eligible_groups,args.seed)
    assignments = [{**r,"item_id":"realwaste-"+r["item_id"]} for r in assignments]
    # Reuse old TRAIN only as training. Consumed originaltest never enters.
    reused = trashnet_training_rows(original_records)
    write_manifest(output/"realwaste-manifest.csv",assignments)
    write_manifest(output/"combined-manifest.csv",assignments+reused)
    load_manifest(output/"combined-manifest.csv")
    creator_text = urllib.request.urlopen(README,timeout=20).read().decode()
    (output/"source-readme.txt").write_text(creator_text,encoding="utf-8")
    provenance = {"source":URL if args.archive_source=="github-pinned" else "https://archive.ics.uci.edu/static/public/908/realwaste.zip","sourceCommit":COMMIT if args.archive_source=="github-pinned" else None,"referenceCreatorCommit":COMMIT,"archiveOrigin":args.archive_source,"archiveSha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"creatorLicense":"CC BY-NC-SA 4.0","creatorLicenseSource":README,"uciLicense":"CC BY 4.0","uciSource":"https://archive.ics.uci.edu/dataset/908/realwaste","licenseConflict":"Creator and UCI terms differ. This round restricted to private noncommercial research; review required before distributing new weights or dataset images.","mapping":MAPPING,"excludedUnsupportedClasses":ignored,"sourceImagesCompatible":len(records),"crossDatasetDuplicateExclusions":[{"label":r["label"],"sha256":r["sha256"]} for r in excluded],"groups":len(eligible_groups),"seed":args.seed,"splitFractions":{"train":.6,"val":.2,"test":.2},"realwasteSplitCounts":{s:dict(Counter(r["label"] for r in assignments if r["split"]==s)) for s in ("train","val","test")},"oldTrashnetTrainReusedAsTraining":len(reused),"oldTrashnetTestExcluded":sum(r["split"]=="test" for r in original),"finalTest":"Only newly frozen RealWaste groups; old TrashNet505 and TACO40 are consumed audit sets and absent from new selection/test.","method":"Exact SHA256 or same-label dHash<=3 plus RGB16x16 MAE<=.04 transitive grouping; excludes RealWaste clusters connected to any TrashNet image before grouped splitting.","limitations":"Single Australian landfill site. No physical item/capture-session IDs supplied. Heuristic groups and randomly held-out images do not prove physical, temporal, geographic, household or user independence. Same-source test does not establish camera deployment accuracy."}
    (output/"provenance.json").write_text(json.dumps(provenance,indent=2),encoding="utf-8")
    print(json.dumps({"manifest":str(output/"combined-manifest.csv"),"counts":provenance["realwasteSplitCounts"],"oldTrainAsTrain":len(reused),"crossDatasetExcluded":len(excluded)}),flush=True)


if __name__ == "__main__":
    main()
