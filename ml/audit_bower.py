"""Bounded pinned Bower annotation audit; never decodes images or runs inference.

Requires requests and duckdb. Fetches footer and only non-image column chunks.
The temporary sparse Parquet must never be used to read its image column.
"""
import collections
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import tempfile

import duckdb
import requests

REVISION = "d76ea26fd69100d6ceac985721e4e1aba2ebc4cd"
SIZE = 225427984
URL = f"https://huggingface.co/datasets/BowerApp/bower-waste-annotations/resolve/{REVISION}/data/train-00000-of-00001.parquet"
COLUMNS = "image_id,image_height,image_width,material,object,x1,y1,x2,y2"


def fetch(start, end):
    with requests.get(URL, headers={"Range": f"bytes={start}-{end}"}, timeout=45, stream=True) as response:
        if response.status_code != 206 or response.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}":
            raise ValueError("Server did not honor bounded range")
        content = response.raw.read(end - start + 2)
        if len(content) != end - start + 1:
            raise ValueError("Range size mismatch")
        return start, content


def main():
    output = Path("artifacts/phone-data-audit.json")
    if output.exists():
        raise ValueError("Preserve existing audit; move it explicitly before rerunning")
    _, trailer = fetch(SIZE - 8, SIZE - 1)
    if trailer[4:] != b"PAR1":
        raise ValueError("Invalid parquet trailer")
    length = int.from_bytes(trailer[:4], "little")
    if length > 1024 * 1024:
        raise ValueError("Footer exceeds audit budget")
    start, footer = fetch(SIZE - 8 - length, SIZE - 9)
    handle, filename = tempfile.mkstemp(suffix=".parquet")
    os.close(handle)
    try:
        with open(filename, "wb") as stream:
            stream.write(b"PAR1")
            stream.seek(start)
            stream.write(footer + trailer)
        connection = duckdb.connect()
        metadata = connection.execute("select row_group_id,path_in_schema,total_compressed_size,dictionary_page_offset,data_page_offset from parquet_metadata(?)", [filename]).fetchall()
        ranges = []
        for group, name, size, dictionary, data in metadata:
            if name not in COLUMNS.split(","):
                continue
            offset = min(x for x in (dictionary, data) if x is not None and x > 0)
            ranges.append((offset, offset + size - 1))
        # Merge nearby annotation chunks, without crossing an image chunk.
        merged = []
        for low, high in sorted(ranges):
            if merged and low - merged[-1][1] < 512:
                merged[-1] = (merged[-1][0], high)
            else:
                merged.append((low, high))
        budget = sum(high-low+1 for low, high in merged) + length + 8
        if budget > 2 * 1024 * 1024:
            raise ValueError("Annotation transfer exceeds 2 MiB cap")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda bounds: fetch(*bounds), merged))
        with open(filename, "r+b") as stream:
            for offset, content in results:
                stream.seek(offset)
                stream.write(content)
        cursor = connection.execute(f"select {COLUMNS} from read_parquet(?)", [filename])
        rows = [dict(zip(COLUMNS.split(","), row)) for row in cursor.fetchall()]
        grouped = collections.defaultdict(list)
        for row in rows:
            grouped[row["image_id"]].append(row)
        plan = json.loads(Path("artifacts/phone-evaluation-plan-v1.json").read_text())
        mapping = plan["mapping"]
        # Pinned physical schema differs from the prose card. Declare this
        # amendment before any predictions; never infer material from object.
        mapping.update({"Plastic - Hard": "plastic", "Plastic - Soft": "plastic", "Plastic - Other": "plastic"})
        eligible = collections.Counter()
        for group in grouped.values():
            unique = {tuple(row[name] for name in COLUMNS.split(",")[1:]) for row in group}
            if len(unique) == 1 and group[0]["material"] in mapping:
                eligible[mapping[group[0]["material"]]] += 1
        invalid = [row for row in rows if not (0 <= row["x1"] < row["x2"] <= row["image_width"] and 0 <= row["y1"] < row["y2"] <= row["image_height"])]
        result = {"source": URL, "revision": REVISION, "parquetBytes": SIZE, "annotationAuditTransferredBytes": budget,
                  "footerSha256": hashlib.sha256(footer).hexdigest(), "rowGroups": len({r[0] for r in metadata}),
                  "rows": len(rows), "uniqueImageIds": len(grouped),
                  "rowsPerImageHistogram": dict(collections.Counter(len(g) for g in grouped.values())),
                  "materialRowCounts": dict(collections.Counter(row["material"] for row in rows)),
                  "materialUniqueImageCounts": dict(collections.Counter(material for group in grouped.values() for material in {r["material"] for r in group})),
                  "actualSchemaMapping": mapping,
                  "singleUniqueAnnotationCandidateCounts": dict(eligible), "invalidPixelXyxyRows": len(invalid),
                  "invalidPixelXyxyExamples": invalid[:5],
                  "multiMaterialImageIds": sum(len({r["material"] for r in group}) > 1 for group in grouped.values()),
                  "annotationRows": rows,
                  "status": "Metadata candidates only; no decoded-image verification, image hash/visual deduplication, overlap audit, final manifest or inference performed."}
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps({k:v for k,v in result.items() if k not in {"annotationRows", "invalidPixelXyxyExamples"}}, indent=2))
    finally:
        os.remove(filename)


if __name__ == "__main__":
    main()
