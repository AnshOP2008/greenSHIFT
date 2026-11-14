"""Build a neutral, source-only submission archive. Never bundle runtime data."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
DIRECTORIES = ("public", "docs", "ml", "tests", "scripts")
ROOT_FILES = ("README.md", ".gitignore", ".env.example", "server.py", "engagement.py", "hydro.py", "alerts.py", "alert_context.py", "waste_model.py", "requirements-ml.txt", "requirements-training.txt", "requirements-inference.txt")


def package(destination):
    target = Path(destination).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    files = [ROOT / name for name in (*ROOT_FILES, "requirements-probe.txt", "requirements-qa.txt", "requirements-benchmark.txt", "LICENSE") if (ROOT / name).is_file()]
    for directory in DIRECTORIES:
        files.extend(p for p in (ROOT / directory).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix not in {".pyc", ".zip"})
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for source in sorted(set(files)):
            archive.write(source, "greenshift/" + source.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(target) as archive:
        if archive.testzip():
            raise RuntimeError("Archive integrity verification failed")
        manifest = archive.namelist()
        if any("__pycache__" in item or item.startswith("greenshift/data/") or item.endswith("/.env") for item in manifest):
            raise RuntimeError("Archive includes forbidden runtime files")
    print(json.dumps({"file": str(target), "files": len(manifest), "bytes": target.stat().st_size,
                      "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/package.py PATH_TO_OUTPUT_ZIP")
    package(sys.argv[1])
