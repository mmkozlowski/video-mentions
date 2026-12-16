"""studio_publish --cover: wrzutka samej okładki (16.12, stała zgoda MK #7).

  python3.13 -m unittest test_studio_publish_cover
"""
import json
import os
import tempfile
import unittest
from pathlib import Path

# Nigdy nie dotykaj prawdziwego wspólnego folderu — moduły liczą ścieżki przy imporcie.
os.environ["STUDIO_SHARED"] = tempfile.mkdtemp(prefix="studio-shared-cover-test-")
import export_studio as ex  # noqa: E402
import studio_publish as sp  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0"


def card():
    formats = [{"format": "reels", "label": "9:16", "file": "final/samples/r1--anim__reels-F.mp4",
                "preview": "final/previews/r1--anim__reels-F.mp4", "thumb": "final/thumbs/r1--anim__reels-F.jpg",
                "duration": 40.0, "versions": [{"file": "x.mp4"}]}]
    return {"id": "r1", "title": "R1", "kind": "rolka", "section": "przeglad", "publishAt": "2027-01-17",
            "variants": [{"id": "r1", "label": "bazowy", "formats": [dict(formats[0], thumb="final/thumbs/r1__reels-F.jpg")]},
                         {"id": "r1--anim", "label": "anim", "formats": formats}],
            "primary": {"variant": "r1--anim", "format": "reels"}}


class CoverPublish(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="cover-src-"))
        self.manifest = ex.OUT / "exports" / "studio-manifest-v2.json"
        self.index = ex.INDEX
        ex.write_json(self.manifest, {"version": 2, "cards": [card()]})
        ex.write_json(self.index, {"version": 1, "projects": [{"id": sp.PROJECT.name, "updated": "old"},
                                                              {"id": "inny", "updated": "old"}]})
        for old in ex.THUMBS.glob("*") if ex.THUMBS.exists() else []:
            old.unlink()
        if ex.VERSIONS.exists():
            for f in ex.VERSIONS.rglob("*"):
                if f.is_file():
                    f.unlink()

    def image(self, name, payload):
        path = self.dir / name
        path.write_bytes(JPEG + payload)
        return path

    def publish(self, cover, **options):
        return sp.publish_cover(cover, "r1", manifest_path=self.manifest, index_path=self.index, **options)

    def formats(self):
        cards = json.loads(self.manifest.read_text())["cards"]
        return {(v["id"], f["format"]): f for v in cards[0]["variants"] for f in v["formats"]}

    def test_replaces_only_thumb_of_primary_variant(self):
        before = self.formats()
        result = self.publish(self.image("a.jpg", b"A"))
        after = self.formats()
        self.assertTrue(result["changed"])
        self.assertEqual(after[("r1--anim", "reels")]["thumb"], "final/thumbs/r1--anim__cover.jpg")
        for key in ("file", "preview", "duration", "versions"):
            self.assertEqual(after[("r1--anim", "reels")][key], before[("r1--anim", "reels")][key], key)
        self.assertEqual(after[("r1", "reels")], before[("r1", "reels")], "inny wariant bez zmian")
        self.assertEqual((ex.THUMBS / "r1--anim__cover.jpg").read_bytes(), JPEG + b"A")

    def test_card_section_and_publish_at_untouched(self):
        self.publish(self.image("a.jpg", b"A"))
        saved = json.loads(self.manifest.read_text())["cards"][0]
        self.assertEqual((saved["section"], saved["publishAt"]), ("przeglad", "2027-01-17"))
        self.assertEqual(saved["primary"], {"variant": "r1--anim", "format": "reels"})

    def test_index_updated_only_for_this_project(self):
        self.publish(self.image("a.jpg", b"A"))
        projects = {p["id"]: p["updated"] for p in json.loads(self.index.read_text())["projects"]}
        self.assertNotEqual(projects[sp.PROJECT.name], "old")
        self.assertEqual(projects["inny"], "old")

    def test_previous_cover_goes_to_versions_and_keeps_two(self):
        for n, payload in enumerate([b"A", b"B", b"C", b"D"]):
            self.publish(self.image(f"{n}.jpg", payload))
            target = ex.THUMBS / "r1--anim__cover.jpg"
            os.utime(target, (1_700_000_000 + n * 120,) * 2)   # różne znaczniki czasu w nazwach wersji
        archived = sorted((ex.VERSIONS / "r1--anim__cover").iterdir())
        self.assertEqual(len(archived), sp.KEEP_VERSIONS)
        self.assertEqual([p.read_bytes() for p in archived], [JPEG + b"B", JPEG + b"C"])
        self.assertEqual((ex.THUMBS / "r1--anim__cover.jpg").read_bytes(), JPEG + b"D")

    def test_same_image_twice_is_noop(self):
        cover = self.image("a.jpg", b"A")
        self.publish(cover)
        result = self.publish(cover)
        self.assertFalse(result["changed"])
        self.assertEqual(list((ex.VERSIONS / "r1--anim__cover").glob("*")) if (ex.VERSIONS / "r1--anim__cover").exists() else [], [])

    def test_explicit_variant_and_format(self):
        self.publish(self.image("a.jpg", b"A"), variant_id="r1", fmt="reels")
        self.assertEqual(self.formats()[("r1", "reels")]["thumb"], "final/thumbs/r1__cover.jpg")
        self.assertEqual(self.formats()[("r1--anim", "reels")]["thumb"], "final/thumbs/r1--anim__reels-F.jpg")

    def test_bad_input_changes_nothing(self):
        before = self.manifest.read_text()
        png = self.dir / "a.png"
        png.write_bytes(b"\x89PNG")
        cases = [(png, {}), (self.dir / "brak.jpg", {}), (self.image("a.jpg", b"A"), {"fmt": "feed"}),
                 (self.image("b.jpg", b"B"), {"variant_id": "nie-ma"})]
        for cover, options in cases:
            with self.subTest(cover=cover.name, **options), self.assertRaises(SystemExit):
                self.publish(cover, **options)
        with self.assertRaises(SystemExit):
            sp.publish_cover(self.image("c.jpg", b"C"), "nie-ma-karty", manifest_path=self.manifest, index_path=self.index)
        self.assertEqual(self.manifest.read_text(), before)
        self.assertFalse((ex.THUMBS / "r1--anim__cover.jpg").exists())


if __name__ == "__main__":
    unittest.main()
