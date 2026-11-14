"""Freeze source-grouped TACO development splits without consulting predictions."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import random

from data import load_manifest
from prepare_external_benchmark import COMMIT, read_exclusions

LABELS = ('cardboard', 'glass', 'metal', 'paper', 'plastic')


def assign(records, seed, excluded_ids, excluded_hashes):
    ids, hashes = set(), set()
    for record in records:
        image_id, digest = record['imageId'], record['sourceImageSha256']
        if image_id in excluded_ids or digest in excluded_hashes:
            raise ValueError('Consumed TACO source in development data')
        if image_id in ids or digest in hashes:
            raise ValueError('Duplicate source ID or source bytes in development data')
        ids.add(image_id); hashes.add(digest)
        if record['label'] not in LABELS:
            raise ValueError('Development accepts only five material classes')
        rights = record['rights']
        if not rights.get('license', '').startswith('https://creativecommons.org/licenses/by/'):
            raise ValueError('Development protocol requires explicit CC BY photo license')
        if not rights.get('author') or not rights.get('sourcePage'):
            raise ValueError('Missing attribution')
    result = []
    for label in LABELS:
        group = sorted((r for r in records if r['label'] == label), key=lambda r: r['imageId'])
        if len(group) < 5:
            raise ValueError('Insufficient class sources for three splits')
        random.Random(f'{seed}:{label}').shuffle(group)
        ntrain, nval = int(len(group) * .6), int(len(group) * .2)
        for index, record in enumerate(group):
            split = 'train' if index < ntrain else 'val' if index < ntrain+nval else 'test'
            result.append({**record, 'split': split, 'item_id': f"taco-source-{record['imageId']}", 'source': 'taco'})
    return result


def write_csv(path, rows):
    values = [{**{key: row[key] for key in ['label','split','item_id','source']}, 'path': os.path.relpath(row['path'], path.parent).replace('\\', '/')} for row in rows]
    if path.exists():
        with path.open(newline='',encoding='utf-8') as stream:
            if list(csv.DictReader(stream)) != values:
                raise ValueError('Previously frozen split differs; refusing overwrite')
        return
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=['path', 'label', 'split', 'item_id', 'source'])
        writer.writeheader()
        writer.writerows(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', default='data/taco-development-v3')
    parser.add_argument('--trashnet-manifest', default='data/trashnet/manifest.csv')
    parser.add_argument('--exclude-manifest', action='append', required=True)
    parser.add_argument('--seed', type=int, default=20261116)
    parser.add_argument('--taco-only', action='store_true', help='Freeze TACO cohorts locally; combine on machine holding original TrashNet images')
    args = parser.parse_args()
    output = Path(args.dataset).resolve()
    if (output/'provenance.json').exists() or (output/'combined-manifest.csv').exists():
        raise ValueError('Frozen development splits already exist')
    payload = (output/'manifest.json').read_bytes()
    manifest = json.loads(payload)
    if manifest['sourceCommit'] != COMMIT or manifest['seed'] != args.seed:
        raise ValueError('Unexpected source commit or selection seed')
    excluded_ids, excluded_hashes, exclusions = read_exclusions(args.exclude_manifest)
    split_provenance = output/'taco-split-provenance.json'
    if split_provenance.exists():
        frozen = json.loads(split_provenance.read_text(encoding='utf-8'))
        if frozen['sourceManifestSha256'] != hashlib.sha256(payload).hexdigest() or frozen['splitManifestSha256'] != hashlib.sha256((output/'taco-manifest.csv').read_bytes()).hexdigest():
            raise ValueError('Frozen source or split manifest changed')
    rows = assign(manifest['records'], args.seed, excluded_ids, excluded_hashes)
    for row in rows:
        row['path'] = str((output/row['path']).resolve())
        if hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Crop changed after photo preparation')
    if args.taco_only:
        path = output/'taco-manifest.csv'
        if path.exists():
            raise ValueError('TACO split already frozen')
        write_csv(path, rows)
        load_manifest(path)
        summary = {'seed':args.seed, 'sourceManifestSha256':hashlib.sha256(payload).hexdigest(),
            'splitManifestSha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'counts':{s:dict(Counter(r['label'] for r in rows if r['split']==s)) for s in ['train','val','test']},
            'exclusionManifests':exclusions, 'status':'TACO splits frozen without inference; combined manifest pending original TrashNet image availability'}
        (output/'taco-split-provenance.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
        print(json.dumps(summary,indent=2))
        return
    original = load_manifest(args.trashnet_manifest)
    reused = [{**r, 'item_id': 'trashnet-'+r['item_id'], 'source':'trashnet'} for r in original if r['split']=='train']
    # Check exact cross-dataset leakage against ALL original cohorts, not only reused train.
    if {r['sha256'] for r in rows} & {r['sha256'] for r in original}:
        raise ValueError('TACO crop duplicates original TrashNet image')
    write_csv(output/'taco-manifest.csv', rows)
    write_csv(output/'combined-manifest.csv', rows+reused)
    load_manifest(output/'combined-manifest.csv')
    provenance = {'sourceManifestSha256':hashlib.sha256(payload).hexdigest(), 'sourceCommit':COMMIT,
        'seed':args.seed, 'splitFractions':{'train':.6,'val':.2,'test':.2},
        'tacoSplitCounts':{s:dict(Counter(r['label'] for r in rows if r['split']==s)) for s in ['train','val','test']},
        'trashnetTrainReused':len(reused), 'trashnetManifestSha256':hashlib.sha256(Path(args.trashnet_manifest).read_bytes()).hexdigest(),
        'exclusionManifests':exclusions, 'excludedSourceImageIds':sorted(excluded_ids),
        'splitManifestSha256':hashlib.sha256((output/'taco-manifest.csv').read_bytes()).hexdigest(),
        'combinedManifestSha256':hashlib.sha256((output/'combined-manifest.csv').read_bytes()).hexdigest(),
        'selection':'Seed and source selection fixed before any predictions; one crop per source ID and downloaded source hash globally. Per-class deterministic 60/20/20 source split with floor train/validation counts.',
        'testStatus':'Frozen, never opened by model inference during preparation. Validation and test contain only newly selected TACO sources. No trash target claim.',
        'rights':'Each photo explicitly CC BY; per-image author, title, source URL, license, evidence hash and derivative description preserved in manifest.json.',
        'limitations':'Ground-truth object crops; source IDs do not prove physical-item, photographer or location independence. No user-photo deployment accuracy claim. Selection availability and license exclusions preserved in source manifest.'}
    (output/'provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    print(json.dumps(provenance, indent=2))


if __name__ == '__main__':
    main()
