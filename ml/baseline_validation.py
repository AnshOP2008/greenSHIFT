"""Measure the frozen v1 bundle ONLY on new development validation images."""
import argparse
import json
from pathlib import Path
import platform
import shutil

from data import LABELS, load_manifest, manifest_digest
from evaluate import metrics
from train_transfer import build_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--model",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--device",choices=["cuda","cpu"],default="cuda")
    parser.add_argument("--source", default="realwaste", choices=["realwaste", "taco"])
    args = parser.parse_args()
    output = Path(args.output); output.mkdir(parents=True,exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("Preserve baseline evidence; choose empty output")
    rows = load_manifest(args.manifest)
    records = [r for r in rows if r["split"] == "val"]
    expected_labels = set(LABELS) if args.source == "realwaste" else set(LABELS)-{"trash"}
    if not records or {r["label"] for r in records} != expected_labels or any(r.get("source") != args.source for r in records):
        raise ValueError("New validation labels/source do not match the declared cohort")
    source = Path(args.model)
    config = json.loads((source/"config.json").read_text())
    expected = {"mean":[.485,.456,.406],"std":[.229,.224,.225]}
    if config.get("architecture") != "resnet18" or config.get("labels") != list(LABELS) or config.get("normalization") != expected or config.get("inputSize") != 224 or config.get("resizeSize") != 256:
        raise ValueError("Incompatible baseline bundle")
    import torch
    from PIL import Image, ImageOps
    from torchvision import transforms
    torch.set_num_threads(2)
    if args.device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested")
        free,total = torch.cuda.mem_get_info()
        budget = min(total*.5,free-1024**3)
        if budget < 2*1024**3:
            raise RuntimeError("Insufficient safe GPU budget")
        torch.cuda.set_per_process_memory_fraction(budget/total,0)
    model = build_model("resnet18",pretrained=False)
    model.load_state_dict(torch.load(source/"best_model.pt",map_location="cpu",weights_only=True)); model.to(args.device).eval()
    transform = transforms.Compose([transforms.Resize(256),transforms.CenterCrop(224),transforms.ToTensor(),transforms.Normalize(expected["mean"],expected["std"])])
    matrix = [[0]*len(LABELS) for _ in LABELS]
    with torch.inference_mode():
        for start in range(0,len(records),8):
            batch = records[start:start+8]
            tensors = []
            for row in batch:
                with Image.open(row["path"]) as image:
                    tensors.append(transform(ImageOps.exif_transpose(image).convert("RGB")))
            predicted = model(torch.stack(tensors).to(args.device)).argmax(1).cpu().tolist()
            for row,pred in zip(batch,predicted):
                matrix[LABELS.index(row["label"])][pred] += 1
    result = metrics(matrix)
    shutil.copy2(source/"best_model.pt",output/"best_model.pt")
    (output/"config.json").write_text(json.dumps(config,indent=2))
    (output/"selected-validation.json").write_text(json.dumps({"epoch":0,"metrics":result,"basis":f"Unmodified v1 checkpoint on new {args.source} validation only"},indent=2))
    provenance = json.loads((Path(args.manifest).resolve().parent/"provenance.json").read_text())
    (output/"training-run.json").write_text(json.dumps({"architecture":"resnet18","manifestSha256":manifest_digest(rows),"arguments":{"skip_test":True},"datasetProvenance":provenance,"testUsedForSelection":False,"trainingPerformed":False,"basis":"Frozen v1 baseline copied for fair new-validation comparison"},indent=2))
    print(json.dumps({"baselineValidationAccuracy":result["accuracy"],"baselineValidationMacroF1":result["macroF1RepresentedClasses"],"n":result["n"]}),flush=True)


if __name__ == "__main__":
    main()
