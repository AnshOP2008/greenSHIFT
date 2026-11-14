"""Original, validation-only DINOv2 frozen-feature experiment; never evaluates test."""
import argparse
from collections import Counter
import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import time

LABELS = ('cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash')
MODEL = 'facebook/dinov2-small'
CANDIDATES = ['majority', 'centroid', 'knn1', 'knn3', 'knn5', 'logistic-C1', 'logistic-C10', 'logistic-C100']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2), encoding='utf-8')


def development_rows(manifest):
    """Read metadata globally, but resolve/hash image bytes ONLY for train and val."""
    manifest = Path(manifest).resolve()
    provenance = json.loads((manifest.parent / 'provenance.json').read_text())
    if sha(manifest) != provenance['combinedManifestSha256']:
        raise ValueError('Frozen combined manifest hash changed')
    source = manifest.parent / 'manifest.json'
    if sha(source) != provenance['sourceManifestSha256']:
        raise ValueError('Frozen source manifest hash changed')
    metadata = {r['path']: r for r in json.loads(source.read_text())['records']}
    with manifest.open(newline='', encoding='utf-8') as stream:
        taco = [r for r in csv.DictReader(stream) if r['source'] == 'taco']
    if Counter(r['split'] for r in taco) != {'train': 89, 'val': 29, 'test': 31}:
        raise ValueError('Expected fixed v3 TACO cohorts 89/29/31')
    excluded = set(provenance['excludedSourceImageIds'])
    groups, digests, source_digests = set(), set(), set()
    for row in taco:
        group = row['item_id']
        source_id = int(group.removeprefix('taco-source-'))
        # All cohort separation uses metadata; no test image is read.
        info = metadata[row['path']]
        if source_id != info['imageId'] or row['label'] != info['label'] or source_id in excluded or group in groups or info['sha256'] in digests or info['sourceImageSha256'] in source_digests:
            raise ValueError('Consumed source or duplicate in frozen metadata')
        groups.add(group)
        digests.add(info['sha256'])
        source_digests.add(info['sourceImageSha256'])
    selected = []
    for row in taco:
        if row['split'] not in {'train', 'val'}:
            continue
        path = (manifest.parent / row['path']).resolve()
        info = metadata[row['path']]
        if row['label'] not in LABELS or sha(path) != info['sha256']:
            raise ValueError('Invalid label or changed development image')
        selected.append({**row, 'path': str(path), 'sha256': info['sha256']})
    return selected


def choose(results):
    # max keeps the first tied candidate, in the predeclared simplicity order.
    return max(results, key=lambda r: r['macroF1RepresentedClasses'])


def require_scheduled_cpu(environ=None, meminfo=None):
    """Explicit CPU experiments are restricted to a scheduled Linux server job."""
    environ = os.environ if environ is None else environ
    if not environ.get('SLURM_JOB_ID'):
        raise RuntimeError('CPU mode requires SLURM_JOB_ID; local/manual execution forbidden')
    if meminfo is None:
        meminfo = Path('/proc/meminfo').read_text()
    available = next((int(line.split()[1]) * 1024 for line in meminfo.splitlines()
                      if line.startswith('MemAvailable:')), 0)
    if available < 8 * 1024 ** 3:
        raise RuntimeError('CPU mode requires at least 8 GiB available host RAM')
    return available


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default='data/taco-development-v3/combined-manifest.csv')
    parser.add_argument('--output', default='models/frozen-probe-v1')
    parser.add_argument('--batch-size', type=int, choices=[8, 16], default=8)
    parser.add_argument('--device', choices=['cuda', 'cpu'], default='cuda')
    args = parser.parse_args()
    started = time.monotonic()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    cache = Path(os.environ.get('GREENSHIFT_HF_CACHE', 'data/huggingface')).resolve()
    project_data = (Path(__file__).resolve().parents[1] / 'data').resolve()
    if not cache.is_relative_to(project_data):
        raise ValueError('GREENSHIFT_HF_CACHE must reside under project/data (mount data volume there)')
    os.environ['HF_HOME'] = str(cache)
    os.environ['HF_HUB_CACHE'] = str(cache / 'hub')
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
    os.environ['OMP_NUM_THREADS'] = '2'
    os.environ['MKL_NUM_THREADS'] = '2'
    protocol = {
        'scope': 'Development validation only; new independent final benchmark required. No generalization claim.',
        'validationPreviouslyUsed': True,
        'validationHistory': 'These same 29 validation crops already selected v3; further selection is adaptive development.',
        'contextOnlyReference': {'v3ValidationMacroF1': 0.6735714285714, 'use': 'Historical development context only; not an extracted candidate or independent comparison'},
        'model': MODEL, 'revisionResolution': 'HfApi.model_info.sha before download',
        'manifestSha256': sha(args.manifest), 'source': 'taco only', 'train': 89, 'val': 29,
        'forbidden': 'No test images, previous consumed 80 images, TrashNet images, or app integration.',
        'features': 'Frozen eval backbone, L2-normalized last_hidden_state CLS; official pinned processor; no augmentation',
        'candidatesInTieOrder': CANDIDATES, 'selection': 'Maximum validation macro-F1 over represented classes; exact ties first candidate',
        'knn': {'metric': 'cosine', 'temperature': .07, 'k': [1, 3, 5], 'ties': 'stable training row order; label order'},
        'logistic': {'C': [1, 10, 100], 'class_weight': 'balanced', 'max_iter': 1000, 'solver': 'lbfgs', 'seed': 20261116},
        'centroid': 'Mean training embeddings by class, then L2 normalization; cosine similarity',
        'requestedDevice': args.device,
        'cpuPolicy': 'Only explicit --device cpu in a Slurm job with >=8 GiB available host RAM; two Torch/BLAS threads; no silent fallback',
        'gpu': {'required': args.device == 'cuda', 'maxMemoryFraction': .5, 'reserveBytes': 1073741824, 'batchSize': args.batch_size},
        'attribution': 'DINOv2: Oquab et al. (2023), Meta; pretrained backbone Apache-2.0. Original probe implementation.',
        'sources': ['https://huggingface.co/facebook/dinov2-small', 'https://github.com/facebookresearch/dinov2/blob/main/LICENSE'],
    }
    write(output / 'protocol.json', protocol)  # Before model resolution, image reads, or validation.
    cpu_available = require_scheduled_cpu() if args.device == 'cpu' else None
    from huggingface_hub import HfApi, hf_hub_download, snapshot_download
    info = HfApi(token=False).model_info(MODEL, token=False)
    revision = info.sha
    card = hf_hub_download(MODEL, 'README.md', revision=revision, cache_dir=str(cache), token=False)
    if 'license: apache-2.0' not in Path(card).read_text():
        raise ValueError('Pinned model card does not declare Apache-2.0')
    write(output / 'resolved-backbone.json', {'model': MODEL, 'revision': revision, 'modelCardSha256': sha(card)})
    rows = development_rows(args.manifest)
    import numpy as np
    import torch
    from PIL import Image, ImageOps
    from transformers import AutoImageProcessor, AutoModel
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    fraction = None
    if args.device == 'cuda':
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA required; CPU fallback forbidden')
        free, total = torch.cuda.mem_get_info()
        fraction = min(.5, (free - 1073741824) / total)
        if fraction <= 0:
            raise RuntimeError('Cannot reserve 1 GiB free GPU memory')
        torch.cuda.set_per_process_memory_fraction(fraction)
        torch.empty(1, device='cuda')  # Require a successful CUDA allocation.
    snapshot = Path(snapshot_download(MODEL, revision=revision, cache_dir=str(cache), token=False, allow_patterns=['*.json', '*.safetensors', 'README.md', 'LICENSE*']))
    processor = AutoImageProcessor.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False, use_fast=False, token=False)
    model = AutoModel.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False, use_safetensors=True, token=False).eval().to(args.device)
    model.requires_grad_(False)
    embeddings = []
    with torch.inference_mode():
        for start in range(0, len(rows), args.batch_size):
            images = []
            for row in rows[start:start + args.batch_size]:
                with Image.open(row['path']) as image:
                    images.append(ImageOps.exif_transpose(image).convert('RGB'))
            inputs = processor(images=images, return_tensors='pt').to(args.device)
            features = model(**inputs).last_hidden_state[:, 0]
            embeddings.append(torch.nn.functional.normalize(features, dim=1).cpu().numpy())
    x = np.concatenate(embeddings)
    y = np.array([LABELS.index(r['label']) for r in rows])
    train = np.array([r['split'] == 'train' for r in rows])
    xt, xv, yt, yv = x[train], x[~train], y[train], y[~train]
    np.savez_compressed(output / 'features.npz', embeddings=x, labels=y, train=train)
    write(output / 'feature-records.json', [{k: r[k] for k in ('sha256', 'label', 'split', 'item_id')} for r in rows])
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import confusion_matrix, f1_score, accuracy_score, precision_recall_fscore_support
    results, artifacts = [], {}
    classes = np.unique(yt)
    for name in CANDIDATES:
        artifact = {'candidate': name, 'labelOrder': LABELS, 'backboneRevision': revision}
        arrays = {}
        if name == 'majority':
            majority = int(np.argmax(np.bincount(yt, minlength=len(LABELS))))
            pred = np.full(len(yv), majority)
            artifact['majorityLabelIndex'] = majority
        elif name == 'centroid':
            centers = np.array([xt[yt == c].mean(axis=0) for c in classes])
            centers /= np.linalg.norm(centers, axis=1, keepdims=True)
            pred = classes[(xv @ centers.T).argmax(axis=1)]
            arrays = {'centroids': centers, 'classes': classes}
        elif name.startswith('knn'):
            k = int(name[3:])
            similarities = xv @ xt.T
            neighbors = np.argsort(-similarities, axis=1, kind='stable')[:, :k]
            votes = np.zeros((len(yv), len(LABELS)))
            for i, nearest in enumerate(neighbors):
                weights = np.exp((similarities[i, nearest] - similarities[i, nearest].max()) / .07)
                np.add.at(votes[i], yt[nearest], weights)
            pred = votes.argmax(axis=1)
            arrays = {'trainEmbeddings': xt, 'trainLabels': yt}
            artifact.update({'k': k, 'temperature': .07})
        else:
            estimator = LogisticRegression(C=float(name.split('C')[1]), class_weight='balanced', max_iter=1000, solver='lbfgs', random_state=20261116).fit(xt, yt)
            if max(estimator.n_iter_) >= 1000:
                raise RuntimeError('Logistic regression did not converge within predeclared limit')
            pred = estimator.predict(xv)
            arrays = {'coef': estimator.coef_, 'intercept': estimator.intercept_, 'classes': estimator.classes_}
        p, r, f, support = precision_recall_fscore_support(yv, pred, labels=range(len(LABELS)), zero_division=0)
        result = {'candidate': name, 'n': len(yv), 'accuracy': float(accuracy_score(yv, pred)), 'macroF1RepresentedClasses': float(f1_score(yv, pred, labels=np.unique(yv), average='macro', zero_division=0)), 'confusionOrder': LABELS, 'confusionMatrix': confusion_matrix(yv, pred, labels=range(len(LABELS))).tolist(), 'perClass': {label: {'precision': float(p[i]), 'recall': float(r[i]), 'f1': float(f[i]), 'support': int(support[i])} for i, label in enumerate(LABELS)}, 'predictions': [{'sha256': row['sha256'], 'actual': row['label'], 'predicted': LABELS[int(pred[i])]} for i, row in enumerate([r for r in rows if r['split'] == 'val'])]}
        results.append(result)
        artifacts[name] = (artifact, arrays)
        write(output / 'candidate-validation.json', results)
    selected = choose(results)
    artifact, arrays = artifacts[selected['candidate']]
    write(output / 'selected-artifact.json', artifact)
    np.savez_compressed(output / 'selected-artifact.npz', **arrays)
    write(output / 'selected-validation.json', {**selected, 'scope': protocol['scope'], 'protocolSha256': sha(output / 'protocol.json')})
    write(output / 'runtime.json', {'elapsedSeconds': time.monotonic() - started, 'requestedDevice': args.device, 'actualDevice': str(next(model.parameters()).device), 'slurmJobId': os.environ.get('SLURM_JOB_ID'), 'cpuAvailableRamBytesAtStart': cpu_available, 'gpu': torch.cuda.get_device_name() if args.device == 'cuda' else None, 'gpuMemoryFraction': fraction, 'peakAllocatedBytes': torch.cuda.max_memory_allocated() if args.device == 'cuda' else None, 'versions': {p: importlib.metadata.version(p) for p in ['torch', 'transformers', 'huggingface-hub', 'safetensors', 'scikit-learn', 'numpy', 'Pillow']}, 'backboneRevision': revision, 'downloadHashes': {str(p.relative_to(snapshot)): sha(p) for p in snapshot.rglob('*') if p.is_file()}, 'processor': processor.to_dict()})
    print(json.dumps({'output': str(output), 'selected': selected['candidate'], 'validationMacroF1': selected['macroF1RepresentedClasses'], 'scope': protocol['scope']}))


if __name__ == '__main__':
    main()
