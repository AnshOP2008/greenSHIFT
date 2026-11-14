"""Synthetic fixtures check training-data safety; not trained-model evidence."""
import io
import stat
import sys
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml"))
from prepare_trashnet import LABELS, extract_images, group_duplicates, split_groups, validate_member


def record(label="plastic", digest="one", dhash=0, color=128):
    return {"path": Path(digest + ".jpg"), "label": label, "sha256": digest, "dhash": dhash, "rgb_thumbnail": (color,) * (16 * 16 * 3)}


class TrainingDataTests(unittest.TestCase):
    def test_archive_traversal_windows_paths_and_symlinks_rejected(self):
        for filename in ("../escape.jpg", "/absolute.jpg", "dataset/../../escape.jpg", "C:/escape.jpg", "folder\\escape.jpg"):
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                member = zipfile.ZipInfo("placeholder")
                member.filename = filename
                validate_member(member)
        link = zipfile.ZipInfo("dataset/plastic/item.jpg")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        with self.assertRaisesRegex(ValueError, "symlink"):
            validate_member(link)

    def test_archive_bomb_limits_are_checked_before_extraction(self):
        member = zipfile.ZipInfo("dataset/plastic/item.jpg")
        member.file_size = 21 * 1024 * 1024
        with self.assertRaises(ValueError):
            validate_member(member)
        member.file_size, member.compress_size = 2 * 1024 * 1024, 1
        with self.assertRaisesRegex(ValueError, "compression ratio"):
            validate_member(member)

    def test_near_grouping_needs_color_confirmation_and_same_label(self):
        records = [record(digest="a", color=10), record(digest="b", color=12), record(digest="c", color=200), record(label="paper", digest="d", color=10)]
        groups = group_duplicates(records, distance=3)
        self.assertEqual(sorted(map(len, groups)), [1, 1, 2])
        self.assertEqual({r["sha256"] for r in max(groups, key=len)}, {"a", "b"})

    def test_exact_duplicate_is_grouped_even_if_labels_disagree(self):
        groups = group_duplicates([record(digest="same", color=10), record(label="paper", digest="same", color=200)])
        self.assertEqual(len(groups), 1)

    def test_seeded_stratified_split_preserves_entire_groups(self):
        groups = [[record(label, f"{label}-{i}", color=i)] for label in LABELS for i in range(10)]
        groups[0].append(record("cardboard", "duplicate-angle", color=0))
        first = split_groups(groups, seed=42)
        second = split_groups(groups, seed=42)
        self.assertEqual([(r["sha256"], r["split"]) for r in first], [(r["sha256"], r["split"]) for r in second])
        groups_to_splits = {}
        for row in first:
            groups_to_splits.setdefault(row["item_id"], set()).add(row["split"])
        self.assertTrue(all(len(splits) == 1 for splits in groups_to_splits.values()))
        for split in ("train", "val", "test"):
            self.assertEqual({r["label"] for r in first if r["split"] == split}, set(LABELS))
        self.assertEqual(Counter(r["split"] for r in first)["test"], 12)

    def test_extract_validates_actual_images_and_writes_only_six_classes(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow optional dependency unavailable")
        stream = io.BytesIO()
        Image.new("RGB", (16, 16), "white").save(stream, format="JPEG")
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            archive = base / "fixture.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                for label in LABELS:
                    bundle.writestr(f"dataset-resized/{label}/{label}1.jpg", stream.getvalue())
                bundle.writestr("dataset-resized/.DS_Store", b"metadata")
                bundle.writestr("__MACOSX/dataset-resized/cardboard/._cardboard9.jpg", b"AppleDouble resource fork")
                bundle.writestr("dataset-resized/glass/._glass1.jpg", b"AppleDouble resource fork")
            rows = extract_images(archive, base / "images")
            self.assertEqual(len(rows), 6)
            self.assertTrue(all(r["path"].is_file() for r in rows))
            self.assertEqual({r["label"] for r in rows}, set(LABELS))


if __name__ == "__main__":
    unittest.main()
