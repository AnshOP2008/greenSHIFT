"""Run the preregistered private noncommercial v2 domain-development comparison.

Preserves v1. Compare frozen v1 versus warmstarted full-finetuned ResNet18 on
NEW RealWaste validation only. Evaluate winner once on untouched RealWaste test.
Fresh TACO final benchmark must already be frozen; it is not consulted here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--initial-model",required=True)
    parser.add_argument("--external-manifest",required=True)
    parser.add_argument("--output-root",default="models")
    args = parser.parse_args()
    root = Path(args.output_root); root.mkdir(parents=True,exist_ok=True)
    protocol = root/"research-v2-protocol.json"
    if protocol.exists():
        raise ValueError("Protocol exists; preserve this round and its frozen decisions")
    external = Path(args.external_manifest)
    fresh = json.loads(external.read_text())
    ids = {r["imageId"] for r in fresh["records"]}
    excluded = set(fresh.get("excludedSourceImageIds",[]))
    if len(fresh["records"]) < 30 or not excluded or ids & excluded:
        raise ValueError("Fresh final TACO benchmark must be frozen and exclude consumed source IDs")
    plan = {"architecture":"resnet18","initialCheckpointSha256":hashlib.sha256((Path(args.initial_model)/"best_model.pt").read_bytes()).hexdigest(),"training":"Original TrashNet TRAIN only plus new RealWaste train; new RealWaste validation/test only","selection":"Maximum new RealWaste validation macro-F1; tie favors frozen baseline","candidateTraining":{"epochs":10,"headEpochs":1,"fullFinetune":True,"patience":3,"seed":20261115},"freshExternalManifestSha256":hashlib.sha256(external.read_bytes()).hexdigest(),"freshExternalSourceIds":sorted(ids),"finalTest":"Once on new RealWaste test after frozen validation selection; fresh TACO once afterwards without tuning","license":"Private noncommercial research; creator CC BY-NC-SA4.0 vs UCI CC BY4.0 conflict recorded. New weight/image redistribution requires review.","oldAudits":"Prior TrashNet505/TACO40 remain consumed historical audits; not used for new candidate selection"}
    protocol.write_text(json.dumps(plan,indent=2))
    directory = Path(__file__).resolve().parent
    def run(script,*arguments):
        subprocess.run([sys.executable,str(directory/script),*map(str,arguments)],check=True)
    baseline = root/"research-v2-baseline"; adapted = root/"research-v2-adapted"; final = root/"research-v2-final"
    run("baseline_validation.py",args.manifest,"--model",args.initial_model,"--output",baseline,"--device","cuda")
    run("train_transfer.py",args.manifest,"--output",adapted,"--architecture","resnet18","--initial-model",args.initial_model,"--skip-test","--device","cuda","--epochs",10,"--head-epochs",1,"--full-finetune","--patience",3,"--seed",20261115)
    run("evaluate_transfer.py",args.manifest,"--candidates",baseline,adapted,"--output",final,"--device","cuda")
    print(json.dumps({"finalEvaluation":str(final),"unchangedV1":args.initial_model,"distribution":"Research-only; new artifact rights review gate"}),flush=True)


if __name__ == "__main__":
    main()
