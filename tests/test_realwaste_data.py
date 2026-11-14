"""Synthetic dataset integrity checks; no training or measured accuracy."""
import csv
import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ml"))
from prepare_realwaste import extract, write_manifest, trashnet_training_rows, MAPPING


class RealWasteDataTest(unittest.TestCase):
    def test_reuses_old_training_only_and_never_old_val_or_test(self):
        rows = [{"oldSplit":split,"oldGroup":split,"label":"paper","source":"trashnet"} for split in ["train","val","test"]]
        reused = trashnet_training_rows(rows)
        self.assertEqual(len(reused),1)
        self.assertEqual(reused[0]["item_id"],"trashnet-train")
        self.assertEqual(reused[0]["split"],"train")

    def test_relative_manifest_paths_preserve_separate_source_and_group(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/"data").mkdir(); (root/"other").mkdir()
            row = {"path":root/"other"/"image.jpg","label":"paper","split":"val","item_id":"realwaste-1","source":"realwaste"}
            file = root/"data"/"manifest.csv"; write_manifest(file,[row])
            with file.open() as stream:
                value = list(csv.DictReader(stream))[0]
            self.assertEqual((file.parent/value["path"]).resolve(),row["path"].resolve())
            self.assertEqual(value["source"],"realwaste")
            self.assertEqual(value["split"],"val")

    def test_extract_supports_uci_prefix_and_excludes_unsupported_materials(self):
        from PIL import Image
        image = io.BytesIO(); Image.new("RGB",(40,40),"green").save(image,format="JPEG")
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); archive=root/"source.zip"
            with zipfile.ZipFile(archive,"w") as bundle:
                for category in list(MAPPING)+["Food Organics","Textile Trash","Vegetation"]:
                    bundle.writestr(f"arbitrary-uci-root/RealWaste/{category}/item.jpg",image.getvalue())
            rows,ignored = extract(archive,root/"images")
            self.assertEqual(len(rows),6)
            self.assertEqual(set(r["label"] for r in rows),set(MAPPING.values()))
            self.assertEqual(ignored,{"Food Organics":1,"Textile Trash":1,"Vegetation":1})

    def test_archive_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); archive=root/"bad.zip"
            with zipfile.ZipFile(archive,"w") as bundle:
                bundle.writestr("../paper/item.jpg",b"invalid")
            with self.assertRaises(ValueError):
                extract(archive,root/"images")


if __name__ == "__main__":
    unittest.main()
