import json
import unittest
from pathlib import Path
import tempfile
from prepare_external_benchmark import COMMIT, photo_rights, read_exclusions


class PhotoRightsTest(unittest.TestCase):
    def test_exclusions_union_consumed_source_ids_and_image_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index, records in enumerate([[{"imageId": 3, "sourceImageSha256": "first"}], [{"imageId": 3}, {"imageId": 9}]]):
                path = Path(directory) / f"{index}.json"
                path.write_text(json.dumps({"sourceCommit": COMMIT, "records": records}))
                paths.append(path)
            ids, hashes, sources = read_exclusions(paths)
            self.assertEqual(ids, {3, 9})
            self.assertEqual(hashes, {"first"})
            self.assertEqual(len(sources), 2)
            self.assertTrue(all(len(row["manifestSha256"]) == 64 for row in sources))

    def test_invalid_exclusions_fail_instead_of_silently_resampling_consumed_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for value in [{"sourceCommit": "different", "records": []}, {"sourceCommit": COMMIT, "records": [{"label": "paper"}]}]:
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):
                    read_exclusions([path])

    def markup(self, license_url):
        image = {"@type": "ImageObject", "license": license_url, "author": {"name": "Test photographer"}, "acquireLicensePage": "https://www.flickr.com/photos/example/1", "contentUrl": "https://live.staticflickr.com/example.jpg"}
        return '<script type="application/ld+json">'+json.dumps({"@graph": [image]})+'</script>'

    def test_extracts_photo_license_not_unrelated_page_license_catalog(self):
        html = self.markup("https://creativecommons.org/licenses/by/2.0/")
        result = photo_rights(html)
        self.assertEqual(result["author"]["name"], "Test photographer")
        self.assertEqual(result["license"], "https://creativecommons.org/licenses/by/2.0/")

    def test_rejects_missing_noncommercial_and_noderivatives_licenses(self):
        for value in ["", "CC", "https://creativecommons.org/licenses/by-nc/2.0/", "https://creativecommons.org/licenses/by-nd/4.0/"]:
            with self.assertRaises(ValueError):
                photo_rights(self.markup(value))

    def test_rejects_unlicensed_image_even_if_other_script_lists_a_license(self):
        with self.assertRaises(ValueError):
            photo_rights('<script type="application/ld+json">'+json.dumps({"@type": "WebSite", "license": "https://creativecommons.org/licenses/by/2.0/"})+'</script>')


if __name__ == "__main__":
    unittest.main()
