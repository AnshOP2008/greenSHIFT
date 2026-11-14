"""Package reviewed local evidence, models and media; performs no publication."""
from pathlib import Path
import hashlib
import json
import zipfile
from package import package

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"


def main():
    ART.mkdir(exist_ok=True)
    source = ART / "greenshift-source.zip"
    if source.exists() and not (ART / "greenshift-source-before-final.zip").exists():
        (ART / "greenshift-source-before-final.zip").write_bytes(source.read_bytes())
    package(source)
    files = [source, ROOT / "LICENSE"]
    for folder in (ROOT / "models", ART / "gallery", ART / "browser-qa", ART / "browser-ml-confirmed", ART / "benchmark", ART / "final-demo", ART / "final-demo-v3", ART / "benchmark-v3", ART / "browser-litter-v3", ART / "alert-context-browser", ART / "browser-engagement-qa", ART / "browser-engagement-ml", ART / "browser-engagement-ml-sanitized", ART / "browser-final-ml", ART / "phone-benchmark-provenance"):
        if folder.exists():
            files.extend(p for p in folder.rglob("*") if p.is_file() and not any(part.startswith('research-v2') for part in p.parts) and p.suffix in {".pt", ".npz", ".json", ".txt", ".md", ".png", ".jpg"}
                         and not (p.parent.name in {"resnet18", "litter-v3-adapted"} and p.name == "best_model.pt"))
    files.extend(p for p in (ART / "greenshift-demo.webm", ART / "greenshift-walkthrough.webm") if p.exists())
    files.extend(p for p in (ART / "fresh25-comparison.json", ART / "fresh25-manifest.json", ART / "fresh25-protocol.json", ART / "siglip-feature-selection.json", ART / "phone-data-audit.json", ART / "phone-evaluation-plan-v1.json", ART / "phone-evaluation-plan-v2.json", ART / "phone-manifest-v1.json", ART / "phone-review-decisions-v1.json", ART / "phone-evaluation-v1.json", ART / "phone-evaluation-summary-v1.json", ART / "external-evaluation.json", ART / "external-evaluation-v2.json", ART / "provider-check.json", ART / "alert-context-live.json") if p.exists())
    destination = ART / "greenshift-submission-bundle.zip"
    manifest = []
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            relative = path.relative_to(ROOT).as_posix()
            archive.write(path, "greenshift/" + relative)
            manifest.append({"path": relative, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        archive.writestr("greenshift/bundle-manifest.json", json.dumps(manifest, indent=2))
        archive.writestr("greenshift/START-HERE.txt", "Extract artifacts/greenshift-source.zip first. Copy models beside server.py. Read README.md and docs/model-card.md. Run scripts/start-demo.ps1 in PowerShell 7 after installing CPU requirements-inference.txt. Current model weights are models/greenshift-selected/best_model.pt, identical to the omitted litter-v3-adapted duplicate. Original v1 weights are models/greenshift-selected-v1-preserved/best_model.pt, identical to the omitted resnet18 duplicate. Photos in screenshots/video retain per-image attribution from artifacts/benchmark/manifest-attribution.json and model browser evidence. This local bundle has not been published or submitted. No verified environmental impact or autonomous sorting accuracy is claimed.")
    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
    print(json.dumps({"bundle": str(destination), "files": len(manifest), "bytes": destination.stat().st_size, "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
