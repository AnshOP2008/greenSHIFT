"""Prepare whole Bower phone photos for agent visual review; no inference or freeze."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import io
import json
from pathlib import Path
import random

import duckdb
from PIL import Image, ImageDraw, ImageOps
import requests

from audit_bower import URL, REVISION, SIZE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/bower-phone-v1"
EXPECTED = "85bc4d92c37c6c09e0cc5b7b3e880cd78f685e363b48df2e693105ad4778b9a2"


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def dhash(image):
    values = list(image.convert("L").resize((9, 8)).getdata())
    result = 0
    for y in range(8):
        for x in range(8):
            result = (result << 1) | (values[y*9+x] > values[y*9+x+1])
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    review_path = OUT / "review-candidates.json"
    if review_path.exists():
        raise ValueError("Review already prepared; preserve it")
    plan = json.loads((ROOT / "artifacts/phone-evaluation-plan-v1.json").read_text())
    plan["version"] = 2
    plan["amendedAtUtc"] = datetime.now(timezone.utc).isoformat()
    plan["mapping"].update({"Plastic - Hard":"plastic", "Plastic - Soft":"plastic", "Plastic - Other":"plastic"})
    plan["sample"] = "Freeze 20 eligible unique whole photos per class (100 total), seed 20261118, only after agent visual review and overlap checks; deterministic reserve order. If insufficient, reduce balanced target before any inference."
    plan["amendmentReason"] = "Physical Parquet plastic vocabulary differs from card. Paper has only40 single-annotation candidates;20/class retains reserves for visual/duplicate exclusions and fits bounded CPU evaluation. No predictions inspected."
    plan_file = ROOT / "artifacts/phone-evaluation-plan-v2.json"
    if plan_file.exists():
        raise ValueError("Amended plan already exists")
    plan_file.write_text(json.dumps(plan,indent=2))
    model = ROOT / "models/litter-v3-adapted/best_model.pt"
    if sha(model) != plan["preselectedModel"]["checkpointSha256"]:
        raise ValueError("Frozen checkpoint mismatch")
    card_url = f"https://huggingface.co/datasets/BowerApp/bower-waste-annotations/raw/{REVISION}/README.md"
    response = requests.get(card_url,timeout=45)
    response.raise_for_status()
    if len(response.content)>100000 or hashlib.sha256(response.content).hexdigest() != "0cbd553fa548083933f539432281075e916c5eb6110a1515b33db3ca0dbe0b5f":
        raise ValueError("Pinned card changed")
    (OUT / "BOWER-README.md").write_bytes(response.content)
    (OUT / "ATTRIBUTION.txt").write_text(f"Bower / Sugi Group AB. bower-waste-annotations. Revision {REVISION}. Creator dataset card declares MIT for this work. {card_url}\nPreserve creator card. Individual photographer releases not independently verified.\n")
    parquet = OUT / "source.parquet"
    if not parquet.exists():
        partial = OUT / "source.parquet.partial"
        count = 0
        with requests.get(URL,timeout=(30,60),stream=True) as response:
            response.raise_for_status()
            with partial.open("wb") as stream:
                for chunk in response.iter_content(1024*1024):
                    count += len(chunk)
                    if count > SIZE:
                        raise ValueError("Dataset exceeded declared size")
                    stream.write(chunk)
        if count != SIZE or sha(partial) != EXPECTED:
            raise ValueError("Pinned Parquet checksum mismatch")
        partial.rename(parquet)
    if sha(parquet) != EXPECTED:
        raise ValueError("Pinned Parquet checksum mismatch")
    audit = json.loads((ROOT / "artifacts/phone-data-audit.json").read_text())
    counts = Counter(row["image_id"] for row in audit["annotationRows"])
    candidate_ids = {row["image_id"] for row in audit["annotationRows"] if counts[row["image_id"]]==1 and row["material"] in plan["mapping"]}
    # Inventory every locally available source image and every manifest reference.
    existing = set(path.resolve() for path in (ROOT/"data").rglob("*") if path.suffix.lower() in {".jpg",".jpeg",".png",".webp"} and OUT not in path.parents)
    missing = []
    for manifest in (ROOT/"data").rglob("*.csv"):
        with manifest.open(encoding="utf-8-sig",newline="") as stream:
            for row in csv.DictReader(stream):
                if row.get("path"):
                    path = (manifest.parent/row["path"]).resolve()
                    if path.exists(): existing.add(path)
                    else: missing.append(str(path))
    prior = []
    for path in sorted(existing):
        try:
            with Image.open(path) as image:
                prior.append((sha(path),dhash(ImageOps.exif_transpose(image)),str(path)))
        except Exception:
            continue
    connection = duckdb.connect()
    connection.execute("SET memory_limit='350MB'")
    connection.execute("SET threads=2")
    records, invalid = [], []
    (OUT/"images").mkdir(exist_ok=True)
    # LIMIT/OFFSET corresponds to physical100-row groups in this pinned file.
    for offset in range(0,2546,100):
        cursor = connection.execute("SELECT image_id,image,image_height,image_width,material,object,x1,y1,x2,y2 FROM read_parquet(?) LIMIT 100 OFFSET ?",[str(parquet),offset])
        names=[item[0] for item in cursor.description]
        for values in cursor.fetchall():
            row=dict(zip(names,values))
            if row["image_id"] not in candidate_ids: continue
            payload=row.pop("image")["bytes"]
            digest=hashlib.sha256(payload).hexdigest()
            with Image.open(io.BytesIO(payload)) as raw:
                raw.verify()
            with Image.open(io.BytesIO(payload)) as raw:
                actual=list(raw.size)
                image=ImageOps.exif_transpose(raw)
                perceptual=dhash(image)
                fmt=raw.format
            if actual != [row["image_width"],row["image_height"]]:
                invalid.append({"imageId":row["image_id"],"reason":"declared/decoded dimension mismatch","decoded":actual})
                continue
            exact=[p for h,d,p in prior if h==digest]
            near=[{"path":p,"distance":(d^perceptual).bit_count()} for h,d,p in prior if (d^perceptual).bit_count()<=5]
            ext={"JPEG":"jpg","PNG":"png","WEBP":"webp"}.get(fmt,"img")
            name=f"{digest}.{ext}"
            (OUT/"images"/name).write_bytes(payload)
            records.append({"imageId":row.pop("image_id"),"label":plan["mapping"][row["material"]],"path":f"images/{name}","sha256":digest,"dhash":f"{perceptual:016x}","format":fmt,"exactPriorMatches":exact,"nearPriorMatches":near,"annotation":row})
        print(f"Prepared group {offset//100+1}/26",flush=True)
    groups=defaultdict(list)
    for record in records: groups[record["sha256"]].append(record["imageId"])
    for record in records:
        record["samePixelHashIds"]=groups[record["sha256"]]
        record["nearSourceIds"]=[other["imageId"] for other in records if other["imageId"]!=record["imageId"] and (int(other["dhash"],16)^int(record["dhash"],16)).bit_count()<=5]
    review=[]
    for label in sorted(set(plan["mapping"].values())):
        pool=sorted([r for r in records if r["label"]==label and not r["exactPriorMatches"]],key=lambda r:r["imageId"])
        random.Random(20261118).shuffle(pool)
        for rank,record in enumerate(pool): record["reserveRank"]=rank+1
        chosen=pool[:40]
        review.extend(chosen)
        for page in range((len(chosen)+19)//20):
            items=chosen[page*20:(page+1)*20]
            sheet=Image.new("RGB",(1500,1100),"white")
            draw=ImageDraw.Draw(sheet)
            for index,record in enumerate(items):
                x=(index%5)*300;y=(index//5)*275
                with Image.open(OUT/record["path"]) as image:
                    thumb=ImageOps.contain(ImageOps.exif_transpose(image).convert("RGB"),(290,235))
                    sheet.paste(thumb,(x+(300-thumb.width)//2,y))
                draw.text((x+5,y+237),f"{label} #{record['reserveRank']} {record['imageId'][:17]}",fill="black")
                draw.text((x+5,y+253),f"nearPrior={len(record['nearPriorMatches'])} nearSource={len(record['nearSourceIds'])}",fill="black")
            sheet.save(OUT/f"review-{label}-{page+1}.jpg",quality=90)
    result={"source":"BowerApp/bower-waste-annotations","sourceRevision":REVISION,"sourceParquetSha256":EXPECTED,"wholePhotos":True,"status":"AWAITING AGENT VISUAL REVIEW; NOT FINAL MANIFEST; NO INFERENCE","planSha256":sha(plan_file),"targetPerClass":20,"seed":20261118,"allDecodedCandidateCounts":dict(Counter(r["label"] for r in records)),"invalid":invalid,"priorAvailableImageCount":len(prior),"missingManifestReferencedFiles":sorted(set(missing)),"records":review,"allCandidateRecords":records,"limitations":["Missing prior source pixels cannot be visually deduplicated; inventory retained.","dHash Hamming<=5 is a review flag, not proof of duplication.","No photographer/capture time/site grouping available.","Single annotation does not prove single object; review required."]}
    review_path.write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in {"records","allCandidateRecords","missingManifestReferencedFiles"}},indent=2))


if __name__ == "__main__": main()
