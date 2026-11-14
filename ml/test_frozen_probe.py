"""Guard tests use synthetic metadata and tiny bytes, never weights or GPU."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from frozen_probe import choose, development_rows, require_scheduled_cpu, sha


class ProbeGuards(unittest.TestCase):
    def test_cpu_refuses_unscheduled_execution(self):
        with self.assertRaisesRegex(RuntimeError, 'SLURM_JOB_ID'):
            require_scheduled_cpu({}, 'MemAvailable: 999999999 kB\n')

    def test_cpu_requires_eight_gib_available(self):
        with self.assertRaisesRegex(RuntimeError, '8 GiB'):
            require_scheduled_cpu({'SLURM_JOB_ID': '123'}, 'MemAvailable: 8388607 kB\n')
        self.assertEqual(require_scheduled_cpu({'SLURM_JOB_ID': '123'}, 'MemAvailable: 8388608 kB\n'), 8 * 1024 ** 3)

    def fixture(self, directory):
        root = Path(directory)
        records, rows = [], []
        for index, split in enumerate(['train'] * 89 + ['val'] * 29 + ['test'] * 31):
            relative = f'image-{index}.jpg'
            payload = f'development-{index}'.encode()
            # Test files intentionally do not exist: reading any would fail.
            if split != 'test':
                (root / relative).write_bytes(payload)
            import hashlib
            records.append({'path': relative, 'label': 'paper', 'imageId': index,
                            'sha256': hashlib.sha256(payload).hexdigest(),
                            'sourceImageSha256': f'source-{index}'})
            rows.append({'path': relative, 'label': 'paper', 'split': split,
                         'item_id': f'taco-source-{index}', 'source': 'taco'})
        rows.append({'path': 'absent-original.jpg', 'label': 'paper', 'split': 'train', 'item_id': 'original', 'source': 'trashnet'})
        manifest = root / 'combined-manifest.csv'
        with manifest.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        source = root / 'manifest.json'
        source.write_text(json.dumps({'records': records}))
        provenance = {'combinedManifestSha256': sha(manifest), 'sourceManifestSha256': sha(source), 'excludedSourceImageIds': []}
        (root / 'provenance.json').write_text(json.dumps(provenance))
        return manifest, provenance

    def test_only_development_images_are_read(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, _ = self.fixture(directory)
            rows = development_rows(manifest)
            self.assertEqual(len(rows), 118)
            self.assertEqual({r['split'] for r in rows}, {'train', 'val'})
            self.assertEqual({r['source'] for r in rows}, {'taco'})

    def test_consumed_source_rejected_before_image_hashing(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, provenance = self.fixture(directory)
            provenance['excludedSourceImageIds'] = [0]
            (Path(directory) / 'provenance.json').write_text(json.dumps(provenance))
            with self.assertRaisesRegex(ValueError, 'Consumed'):
                development_rows(manifest)

    def test_manifest_mutation_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, _ = self.fixture(directory)
            with manifest.open('a') as stream:
                stream.write('\n')
            with self.assertRaisesRegex(ValueError, 'hash changed'):
                development_rows(manifest)

    def test_validation_selection_ties_keep_declared_order(self):
        results = [{'candidate': name, 'macroF1RepresentedClasses': score}
                   for name, score in [('majority', .1), ('centroid', .8), ('knn1', .8)]]
        self.assertEqual(choose(results)['candidate'], 'centroid')


if __name__ == '__main__':
    unittest.main()
