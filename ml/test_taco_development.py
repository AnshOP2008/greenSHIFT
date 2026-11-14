import unittest
from pathlib import Path
import tempfile
from prepare_taco_development import LABELS, assign, write_csv


def records():
    return [{'imageId':i*10+j, 'sourceImageSha256':f'{i}-{j}', 'label':label,
             'rights':{'license':'https://creativecommons.org/licenses/by/2.0/', 'author':{'name':'Photographer'}, 'sourcePage':'https://example.org/photo'}}
            for i,label in enumerate(LABELS) for j in range(10)]


class DevelopmentSplitTest(unittest.TestCase):
    def test_frozen_split_preserved_and_changed_assignment_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'split.csv'
            rows = [{'path':str(Path(directory)/'crop.jpg'), 'label':'paper', 'split':'train', 'item_id':'taco-source-1', 'source':'taco'}]
            write_csv(path,rows)
            frozen = path.read_bytes()
            write_csv(path,rows)
            self.assertEqual(path.read_bytes(),frozen)
            rows[0]['split']='test'
            with self.assertRaisesRegex(ValueError,'refusing overwrite'):
                write_csv(path,rows)
            self.assertEqual(path.read_bytes(),frozen)

    def test_stratified_deterministic_source_splits(self):
        rows = records()
        first = assign(rows,20261116,set(),set())
        second = assign(list(reversed(rows)),20261116,set(),set())
        self.assertEqual(first, second)
        for label in LABELS:
            self.assertEqual([sum(r['label']==label and r['split']==s for r in first) for s in ['train','val','test']], [6,2,2])
        self.assertEqual(len({r['item_id'] for r in first}),50)

    def test_consumed_ids_and_hashes_both_fail_closed(self):
        for ids,hashes in [({0},set()),(set(),{'0-0'})]:
            with self.assertRaisesRegex(ValueError,'Consumed'):
                assign(records(),1,ids,hashes)

    def test_duplicate_sources_rejected_before_splitting(self):
        for key in ['imageId','sourceImageSha256']:
            rows = records()
            rows[1][key] = rows[0][key]
            with self.assertRaisesRegex(ValueError,'Duplicate'):
                assign(rows,1,set(),set())

    def test_noncommercial_and_unknown_rights_rejected(self):
        for license_url in ['', 'https://creativecommons.org/licenses/by-nc/4.0/', 'https://creativecommons.org/licenses/by-nd/4.0/']:
            rows = records()
            rows[0]['rights']['license'] = license_url
            with self.assertRaisesRegex(ValueError,'CC BY'):
                assign(rows,1,set(),set())


if __name__ == '__main__':
    unittest.main()
