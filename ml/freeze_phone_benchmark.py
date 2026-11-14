"""Freeze first20 eligible whole photos/class after recorded visual review.

Usage: python ml/freeze_phone_benchmark.py path/to/review-decisions.json
Decisions: {reviewer,reviewedAtUtc,excludedRanks:{class:{rank:reason}},notes}.
No inference; existing frozen manifests cannot be overwritten.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    directory=ROOT/"data/bower-phone-v1"
    final=directory/"manifest.json"
    if final.exists(): raise ValueError("Preserve frozen manifest")
    review_path=Path(sys.argv[1]).resolve()
    decisions=json.loads(review_path.read_text())
    if not all(decisions.get(k) for k in ("reviewer","reviewedAtUtc","excludedRanks")):
        raise ValueError("Recorded reviewer, timestamp and class decisions required")
    candidates=json.loads((directory/"review-candidates.json").read_text())
    plan=ROOT/"artifacts/phone-evaluation-plan-v2.json"
    policy=json.loads(plan.read_text())
    if policy.get("preReviewPlanSha256",digest(plan))!=candidates["planSha256"]: raise ValueError("Preparation plan chain mismatch")
    model=ROOT/"models/litter-v3-adapted/best_model.pt"
    frozen=json.loads(plan.read_text())["preselectedModel"]["checkpointSha256"]
    if digest(model)!=frozen: raise ValueError("Checkpoint changed")
    selected=[]
    for label in ("cardboard","glass","metal","paper","plastic"):
        if label not in decisions["excludedRanks"]: raise ValueError(f"No review for {label}")
        exclusions=decisions["excludedRanks"][label]
        pool=sorted([r for r in candidates["records"] if r["label"]==label and str(r["reserveRank"]) not in exclusions],key=lambda r:r["reserveRank"])
        eligible=[r for r in pool if not r["exactPriorMatches"] and not r["nearPriorMatches"] and not r["nearSourceIds"] and len(r["samePixelHashIds"])==1]
        if len(eligible)<20: raise ValueError(f"Insufficient reviewed {label} candidates")
        for record in eligible[:20]:
            # Publish neutral paths and reviewed evidence only, never local
            # historical path inventories or absolute account directories.
            selected.append({key:record[key] for key in ("imageId","label","path","sha256","dhash","format","annotation","reserveRank")})
    hashes=set()
    for record in selected:
        if digest(directory/record["path"])!=record["sha256"]: raise ValueError("Image changed")
        if record["sha256"] in hashes: raise ValueError("Duplicate selected pixels")
        hashes.add(record["sha256"])
    result={"source":candidates["source"],"sourceRevision":candidates["sourceRevision"],"sourceParquetSha256":candidates["sourceParquetSha256"],"wholePhotos":True,"task":"whole phone photograph single eligible annotated object/material","planSha256":digest(plan),"visualReviewSha256":digest(review_path),"reviewer":decisions["reviewer"],"reviewedAtUtc":decisions["reviewedAtUtc"],"frozenCheckpointSha256":frozen,"records":selected,"limitations":candidates["limitations"]+["Only244 locally available prior images were pixel-checked;6114 historical manifest-referenced images unavailable.","Publisher human-reviewed labels and MIT dataset statement; individual photographer releases not independently verified.","Convenience phone corpus; no Indian user pilot or disposal/environment outcome claim."]}
    final.write_text(json.dumps(result,indent=2))
    (directory/"manifest.sha256").write_text(digest(final)+"\n")
    print(json.dumps({"count":len(selected),"manifestSha256":digest(final),"checkpointSha256":frozen}))


if __name__=="__main__": main()
