"""Bounded SigLIP2 zero-shot DEVELOPMENT probe; never run on a laptop or test images."""
import argparse
import importlib.metadata
import json
import math
import os
import shutil
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frozen_probe import development_rows, sha

LABELS = ('cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash')
MODEL = 'google/siglip2-base-patch16-224'
REVISION = '75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2'
REFERENCE = 0.6735714285714286
CANDIDATES = (
    ('generic', tuple(f'a photo of {material} waste' for material in LABELS)),
    ('detailed', (
        'a photo of discarded cardboard packaging, a corrugated cardboard box',
        'a photo of discarded glass, a glass bottle or glass jar',
        'a photo of discarded metal, an aluminum or steel food or drink can',
        'a photo of discarded paper, a paper sheet, book or newspaper',
        'a photo of discarded plastic, plastic film, a plastic bag or plastic bottle',
        'a photo of mixed nonrecyclable trash or other residual waste',
    )),
)


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def protocol(manifest_hash, device):
    return {'scope': 'Adaptive development validation only; no independent generalization claim or promotion.',
            'model': MODEL, 'revision': REVISION, 'license': 'Apache-2.0',
            'manifestSha256': manifest_hash, 'source': 'taco only',
            'developmentImageHashing': {'train': 89, 'val': 29}, 'inference': {'val': 29},
            'forbidden': ['test inference', 'previous consumed 100 Bower images', 'TrashNet images', 'fitted heads', 'fine tuning', 'app promotion'],
            'validationPreviouslyUsed': True, 'contextOnlyV3ValidationMacroF1': REFERENCE,
            'candidatesInTieOrder': [{'candidate': name, 'texts': texts} for name, texts in CANDIDATES],
            'labelOrder': LABELS, 'selection': 'Highest macro-F1 over classes represented in validation; exact ties first predeclared candidate',
            'prediction': 'Argmax logits_per_image; exact score ties first label; no threshold or fitted calibration',
            'preprocessing': {'officialPinnedProcessor': True, 'padding': 'max_length', 'max_length': 64, 'truncation': True, 'augmentation': False},
            'runtime': {'device': device, 'batchSize': 1, 'threads': 2, 'slurmRequired': True,
                        'gpuMemoryFractionMaximum': .5, 'gpuReserveBytes': 1024**3,
                        'cpuExplicitOnly': True, 'cpuAllocatedAndAvailableGiBMinimum': 8},
            'sources': ['https://huggingface.co/google/siglip2-base-patch16-224',
                        'https://arxiv.org/abs/2502.14786',
                        'https://huggingface.co/docs/transformers/model_doc/siglip2']}


def prediction(logits):
    if len(logits) != len(LABELS) or not all(math.isfinite(x) for x in logits):
        raise ValueError('Expected six finite logits')
    return max(range(len(LABELS)), key=lambda i: logits[i])


def metrics(actual, predicted):
    if len(actual) != len(predicted) or not actual:
        raise ValueError('Expected nonempty aligned observations')
    matrix = [[0] * len(LABELS) for _ in LABELS]
    for truth, guess in zip(actual, predicted):
        if truth not in LABELS or guess not in LABELS:
            raise ValueError('Unsupported material label')
        matrix[LABELS.index(truth)][LABELS.index(guess)] += 1
    per_class = {}
    for i, label in enumerate(LABELS):
        tp, support = matrix[i][i], sum(matrix[i])
        positives = sum(row[i] for row in matrix)
        precision = tp / positives if positives else 0.
        recall = tp / support if support else 0.
        f1 = 2 * tp / (support + positives) if support + positives else 0.
        per_class[label] = {'precision': precision, 'recall': recall, 'f1': f1, 'support': support}
    represented = [v['f1'] for v in per_class.values() if v['support']]
    return {'n': len(actual), 'accuracy': sum(matrix[i][i] for i in range(len(LABELS))) / len(actual),
            'macroF1RepresentedClasses': sum(represented) / len(represented),
            'confusionOrder': LABELS, 'confusionMatrix': matrix, 'perClass': per_class}


def choose(results):
    order = [name for name, _ in CANDIDATES]
    if sorted(r['candidate'] for r in results) != sorted(order):
        raise ValueError('Require exactly the two predeclared candidates')
    return max(results, key=lambda r: (r['macroF1RepresentedClasses'], -order.index(r['candidate'])))


def require_job(device, environ=None, meminfo=None):
    environ = os.environ if environ is None else environ
    if not environ.get('SLURM_JOB_ID'):
        raise RuntimeError('SLURM_JOB_ID required; laptop/manual execution forbidden')
    if int(environ.get('SLURM_CPUS_PER_TASK', '0')) < 2:
        raise RuntimeError('Slurm job must allocate at least two CPUs for two threads')
    if device == 'cuda':
        from slurm_device import ensure_cuda_assignment
        try:
            return ensure_cuda_assignment(environ)
        except Exception as exc:
            raise RuntimeError('Slurm GPU allocation could not be verified') from exc
    if device != 'cpu':
        raise ValueError('Unsupported device')
    allocated = int(environ.get('SLURM_MEM_PER_NODE', '0'))
    allocated = max(allocated, int(environ.get('SLURM_MEM_PER_CPU', '0')) * int(environ.get('SLURM_CPUS_PER_TASK', '1')))
    if allocated < 8192:
        raise RuntimeError('CPU job must reserve at least 8 GiB RAM')
    meminfo = Path('/proc/meminfo').read_text() if meminfo is None else meminfo
    available = next((int(line.split()[1]) * 1024 for line in meminfo.splitlines() if line.startswith('MemAvailable:')), 0)
    if available < 8 * 1024**3:
        raise RuntimeError('CPU mode requires at least 8 GiB available RAM')
    return available


def configure_storage():
    volume = Path('/data').resolve()
    if os.name != 'posix' or not volume.is_dir() or volume.stat().st_dev == Path('/').stat().st_dev:
        raise RuntimeError('/data must be a separate filesystem; no system-disk cache or temporary files')
    workspace = Path.cwd().resolve()
    if not workspace.is_relative_to(volume) or workspace.stat().st_dev != volume.stat().st_dev:
        raise RuntimeError('Project workspace must reside on the separate /data filesystem')
    if shutil.disk_usage(workspace).free < 20 * 1024**3:
        raise RuntimeError('At least 20 GiB free project-volume space is required')
    cache = workspace / '.runtime' / 'cache' / 'zeroshot'
    temporary = workspace / '.runtime' / 'tmp' / 'zeroshot'
    for directory in (cache, temporary):
        if not directory.resolve().is_relative_to(workspace):
            raise RuntimeError('Cache/temp escape project /data workspace')
        ancestor = directory
        while not ancestor.exists():
            ancestor = ancestor.parent
        if ancestor.stat().st_dev != volume.stat().st_dev:
            raise RuntimeError('Cache/temp must use project /data filesystem')
        directory.mkdir(parents=True, exist_ok=True)
    os.environ.update(HF_HOME=str(cache), HF_HUB_CACHE=str(cache / 'hub'),
                      HF_HUB_DISABLE_IMPLICIT_TOKEN='1', TMPDIR=str(temporary),
                      TMP=str(temporary), TEMP=str(temporary), XDG_CACHE_HOME=str(cache / 'xdg'),
                      TORCH_HOME=str(cache / 'torch'), OMP_NUM_THREADS='2', MKL_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2')
    tempfile.tempdir = str(temporary)
    return cache


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default='data/taco-development-v3/combined-manifest.csv')
    parser.add_argument('--output', default='models/zeroshot-probe-v1')
    parser.add_argument('--device', choices=['cuda', 'cpu'], default='cuda')
    args = parser.parse_args()
    started = time.monotonic()
    job_context = require_job(args.device)
    cpu_available = job_context if args.device == 'cpu' else None
    device_assignment = job_context if args.device == 'cuda' else {'method': 'scheduled-cpu'}
    cache = configure_storage()
    output = Path(args.output).resolve()
    workspace = Path.cwd().resolve()
    if not output.is_relative_to(workspace):
        raise RuntimeError('Output must reside under the project workspace')
    ancestor = output
    while not ancestor.exists():
        ancestor = ancestor.parent
    if ancestor.stat().st_dev != workspace.stat().st_dev:
        raise RuntimeError('Output must use the project /data filesystem')
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'protocol.json', protocol(sha(args.manifest), args.device))
    # Protocol is durable BEFORE image hashing, downloading weights, or extraction.
    rows = development_rows(args.manifest)
    validation = [row for row in rows if row['split'] == 'val']
    import torch
    from PIL import Image, ImageOps
    from huggingface_hub import hf_hub_download, snapshot_download
    from transformers import AutoModel, AutoProcessor
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    fraction = None
    if args.device == 'cuda':
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA required; no automatic CPU fallback')
        free, total = torch.cuda.mem_get_info()
        fraction = min(.5, (free - 1024**3) / total)
        if fraction <= 0:
            raise RuntimeError('Cannot reserve 1 GiB GPU memory')
        torch.cuda.set_per_process_memory_fraction(fraction)
        torch.empty(1, device='cuda')
    card = hf_hub_download(MODEL, 'README.md', revision=REVISION, cache_dir=str(cache), token=False)
    if 'license: apache-2.0' not in Path(card).read_text(encoding='utf-8'):
        raise RuntimeError('Pinned model card must declare Apache-2.0')
    snapshot = Path(snapshot_download(MODEL, revision=REVISION, cache_dir=str(cache), token=False,
                                     allow_patterns=['*.json', '*.safetensors', '*.model', '*.txt', 'README.md', 'LICENSE*']))
    load = {'local_files_only': True, 'trust_remote_code': False, 'token': False, 'revision': REVISION}
    processor = AutoProcessor.from_pretrained(snapshot, **load)
    model = AutoModel.from_pretrained(snapshot, use_safetensors=True, **load).eval().to(args.device)
    model.requires_grad_(False)
    results = []
    with torch.inference_mode():
        for name, texts in CANDIDATES:
            predictions = []
            for row in validation:
                with Image.open(row['path']) as source:
                    image = ImageOps.exif_transpose(source).convert('RGB')
                inputs = processor(images=[image], text=list(texts), padding='max_length',
                                   max_length=64, truncation=True, return_tensors='pt').to(args.device)
                logits = model(**inputs).logits_per_image[0].float().cpu().tolist()
                predictions.append({'sha256': row['sha256'], 'actual': row['label'],
                                    'predicted': LABELS[prediction(logits)], 'logits': logits})
            result = {'candidate': name, **metrics([p['actual'] for p in predictions], [p['predicted'] for p in predictions]), 'predictions': predictions}
            write(output / (name + '-validation.json'), result)
            results.append(result)
    selected = choose(results)
    write(output / 'selection.json', {'candidate': selected['candidate'], 'validationMacroF1': selected['macroF1RepresentedClasses'],
          'contextOnlyV3ValidationMacroF1': REFERENCE, 'differenceFromHistoricalV3': selected['macroF1RepresentedClasses'] - REFERENCE,
          'scope': 'Reused development validation; no independent test or promotion', 'protocolSha256': sha(output / 'protocol.json')})
    write(output / 'runtime.json', {'elapsedSeconds': time.monotonic() - started, 'device': args.device,
          'scheduledJob': True, 'deviceAssignment': device_assignment, 'cpuAvailableRamBytesAtStart': cpu_available, 'gpuMemoryFraction': fraction,
          'peakAllocatedBytes': torch.cuda.max_memory_allocated() if args.device == 'cuda' else None,
          'model': MODEL, 'revision': REVISION, 'modelCardSha256': sha(card),
          'downloadHashes': {str(p.relative_to(snapshot)): sha(p) for p in snapshot.rglob('*') if p.is_file()},
          'versions': {p: importlib.metadata.version(p) for p in ['torch', 'transformers', 'huggingface-hub', 'safetensors', 'numpy', 'Pillow', 'tokenizers']}})
    print(json.dumps({'candidate': selected['candidate'], 'validationMacroF1': selected['macroF1RepresentedClasses'], 'scope': 'Development only; no promotion'}))


if __name__ == '__main__':
    main()
