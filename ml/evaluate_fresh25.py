"""One-time frozen whole-photo comparison; no fitting or model selection."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zeroshot_probe import require_job,configure_storage,MODEL,REVISION
from evaluate import metrics
from data import LABELS


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    require_job('cpu');cache=configure_storage()
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    output=Path('models/fresh25-comparison')
    output.mkdir(exist_ok=False)
    manifest=Path('data/bower-phone-v1/fresh25-manifest.json')
    protocol=Path('artifacts/fresh25-protocol.json')
    policy=json.loads(protocol.read_text());dataset=json.loads(manifest.read_text())
    assert digest(manifest)==policy['manifestSha256']
    head=Path('models/siglip-feature-probe-v1/selected-artifact.npz')
    reference=Path('models/litter-v3-adapted')
    assert digest(head)==policy['models']['candidateHeadSha256']
    assert digest(reference/'best_model.pt')==policy['models']['referenceCheckpointSha256']
    assert REVISION==policy['models']['candidateBackboneRevision']
    (output/'protocol.json').write_bytes(protocol.read_bytes())
    import numpy as np
    import torch
    from PIL import Image,ImageOps
    from huggingface_hub import snapshot_download
    from transformers import AutoModel,AutoImageProcessor
    torch.set_num_threads(2);torch.set_num_interop_threads(2)
    snapshot=snapshot_download(MODEL,revision=REVISION,cache_dir=str(cache),token=False,local_files_only=True)
    processor=AutoImageProcessor.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False,use_fast=False)
    model=AutoModel.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    model.requires_grad_(False)
    with np.load(head,allow_pickle=False) as bundle:
        coef=bundle['coef'];intercept=bundle['intercept'];classes=bundle['classes']
    assert coef.ndim==2 and coef.shape[0]==len(classes) and all(int(c) in range(len(LABELS)) for c in classes)
    os.environ['GREENSHIFT_MODEL_PATH']=str(reference.resolve());os.environ['GREENSHIFT_ENABLE_ML']='1';os.environ['GREENSHIFT_CPU_THREADS']='2'
    import waste_model
    matrices={name:[[0]*len(LABELS) for _ in LABELS] for name in ('candidate','reference')}
    records=[];failures=[]
    for row in dataset['records']:
        path=manifest.parent/row['path'];raw=path.read_bytes();assert digest(path)==row['sha256']
        try:
            start=time.monotonic()
            with Image.open(path) as source:image=ImageOps.exif_transpose(source).convert('RGB')
            with torch.inference_mode():
                feature=model.get_image_features(**processor(images=[image],return_tensors='pt'))
                x=torch.nn.functional.normalize(feature,dim=1).cpu().numpy()
            guess=LABELS[int(classes[(x@coef.T+intercept).argmax(axis=1)[0]])]
            candidate_seconds=time.monotonic()-start
            start=time.monotonic();result=waste_model.classify(raw)
            if not result.get('available'):raise RuntimeError('Reference inference unavailable')
            reference_seconds=time.monotonic()-start
            for name,prediction in [('candidate',guess),('reference',result['material'])]:
                matrices[name][LABELS.index(row['label'])][LABELS.index(prediction)]+=1
            records.append({'imageId':row['imageId'],'sha256':row['sha256'],'actual':row['label'],'candidate':guess,'reference':result['material'],'candidateSeconds':candidate_seconds,'referenceSeconds':reference_seconds})
        except Exception as error:
            failures.append({'imageId':row['imageId'],'errorType':type(error).__name__})
    report={'manifestSha256':digest(manifest),'protocolSha256':digest(protocol),'attempted':len(dataset['records']),'pairedSuccessful':len(records),'failures':failures,'metrics':{name:metrics(matrix) for name,matrix in matrices.items()},'predictions':records,'limitations':dataset['limitations'],'selectionPolicy':'Both models frozen before inference; no tuning/selection from final outcomes','runtime':{'device':'cpu','threads':2,'torch':str(torch.__version__)}}
    (output/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({name:{'accuracy':m['accuracy'],'macroF1':m['macroF1RepresentedClasses']} for name,m in report['metrics'].items()}))


if __name__=='__main__':main()
