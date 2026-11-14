"""Frozen v3 litter-domain experiment; never reuse consumed external cohorts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from data import load_manifest, manifest_digest


def main():
    manifest = Path(sys.argv[1])
    initial = Path(sys.argv[2])
    root = Path('models')
    protocol = root/'litter-v3-protocol.json'
    if protocol.exists():
        raise ValueError('Preserve prior protocol/results; no implicit rerun')
    rows = load_manifest(manifest)
    for split in ('val', 'test'):
        records = [r for r in rows if r['split'] == split]
        if not records or any(r.get('source') != 'taco' for r in records):
            raise ValueError('New validation/test must be TACO only')
    provenance = json.loads((manifest.parent/'provenance.json').read_text())
    protocol.write_text(json.dumps({'manifestSha256':manifest_digest(rows), 'dataset':provenance,
        'initialCheckpointSha256':hashlib.sha256((initial/'best_model.pt').read_bytes()).hexdigest(),
        'selection':'new validation macro-F1 only; ties favor frozen baseline',
        'training':'15 maximum epochs, head1 then full fine-tuning, patience4, seed20261116; equal expected training-source mass; class-balanced loss',
        'test':'winner only, once after validation selection; five represented material classes; no OOD claim'},indent=2))
    def run(script,*args):
        subprocess.run([sys.executable,str(Path(__file__).parent/script),*map(str,args)],check=True)
    baseline, adapted, final = [root/name for name in ('litter-v3-baseline','litter-v3-adapted','litter-v3-final')]
    run('baseline_validation.py',manifest,'--model',initial,'--output',baseline,'--source','taco','--device','cuda')
    run('train_transfer.py',manifest,'--initial-model',initial,'--output',adapted,'--architecture','resnet18','--skip-test','--allow-partial-evaluation','--balance-sources','--device','cuda','--epochs',15,'--head-epochs',1,'--patience',4,'--full-finetune','--seed',20261116)
    run('evaluate_transfer.py',manifest,'--candidates',baseline,adapted,'--output',final,'--device','cuda')


if __name__ == '__main__':
    main()
