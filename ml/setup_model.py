"""Explicit network-only setup. Inference itself never downloads remote weights."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", default="main", help="Prefer a reviewed immutable Hugging Face commit SHA")
    parser.add_argument("--output", default=str(Path(__file__).resolve().parents[1] / "models" / "trash-net"))
    args = parser.parse_args()
    from huggingface_hub import model_info
    from transformers import AutoImageProcessor, AutoModelForImageClassification
    model_id = "prithivMLmods/Trash-Net"
    commit = model_info(model_id, revision=args.revision).sha
    processor = AutoImageProcessor.from_pretrained(model_id, revision=commit, trust_remote_code=False)
    model = AutoModelForImageClassification.from_pretrained(model_id, revision=commit, trust_remote_code=False, use_safetensors=True)
    destination = Path(args.output)
    destination.mkdir(parents=True, exist_ok=True)
    processor.save_pretrained(destination)
    model.save_pretrained(destination, safe_serialization=True)
    (destination / "provenance.json").write_text(json.dumps({"model": model_id, "revision": commit, "license": "apache-2.0 (upstream model card)", "dataset": "garythung/trashnet (MIT)", "local_evaluation": "not performed"}, indent=2), encoding="utf-8")
    print(f"Saved model and immutable revision provenance to {destination}")


if __name__ == "__main__":
    main()

