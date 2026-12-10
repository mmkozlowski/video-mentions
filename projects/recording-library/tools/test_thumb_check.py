"""Testy bramki miniatur na syntetycznych obrazach: python3.13 -m unittest test_thumb_check (z katalogu tools/).

„Twarz” to czerwony prostokąt, a detektor w testach znajduje jego ramkę. Dzięki temu geometria (oczy, szerokość,
krawędzie, skala) jest sprawdzana niezależnie od kaskady Haara.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import thumb_check
import thumb_preview

FACE_COLOR = (255, 0, 0)
W, H = 1280, 720


def red_box_face(rgb):
    red = (rgb[:, :, 0] > 240) & (rgb[:, :, 1] < 20) & (rgb[:, :, 2] < 20)
    ys, xs = np.nonzero(red)
    if not len(xs):
        return None
    x, y, w, h = int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
    return x, y, w, h, y + h * 0.4, False


def make_cutout(size=(1000, 1400), face=(370, 200, 260, 300), body=(200, 150, 800, 1400), mode="RGBA", opaque=False):
    """Postać: szara elipsa (głowa + tułów do dołu wycinka) z czerwoną „twarzą”, tło przezroczyste."""
    img = Image.new("RGBA", size, (0, 0, 0, 255 if opaque else 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse(body, fill=(120, 120, 120, 255))
    x, y, w, h = face
    draw.rectangle((x, y, x + w - 1, y + h - 1), fill=FACE_COLOR + (255,))
    return img.convert(mode) if mode != "RGBA" else img


def compose(cutout, scale, dx, dy):
    """Miniatura 1280×720: wycinek przeskalowany i wklejony z alfą (to, co robi compose_v3)."""
    thumb = Image.new("RGB", (W, H), (20, 30, 60))
    small = cutout.resize((round(cutout.width * scale), round(cutout.height * scale)), Image.NEAREST)
    thumb.paste(small, (round(dx), round(dy)), small)
    return thumb


class ThumbCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def check(self, cutout, thumb):
        cut_path, thumb_path = self.root / "cut.png", self.root / "miniatura-A.png"
        cutout.save(cut_path)
        thumb.save(thumb_path)
        return thumb_check.run(thumb_path, cut_path, detect_face=red_box_face)

    def test_well_placed_figure_passes_and_writes_check_json(self):
        # Skala 0,9: twarz 234 px = 18,3% szerokości; oczy 0,9·(200+120) − 18 = 270 px = 37,5% wysokości.
        report = self.check(make_cutout(), compose(make_cutout(), 0.9, 500, -18))
        self.assertEqual(report["result"], "PASS", report["failed"])
        m = report["metrics"]
        self.assertAlmostEqual(m["eyes_pct"], 37.5, delta=0.3)
        self.assertAlmostEqual(m["face_width_pct"], 18.3, delta=0.2)
        self.assertEqual(m["cut_at_edge"], [], "dół ucięty — tak ma być")
        saved = json.loads((self.root / "miniatura-A.check.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["result"], "PASS")
        self.assertEqual(saved["failed"], [])

    def test_eyes_too_low_fail(self):
        report = self.check(make_cutout(), compose(make_cutout(), 0.9, 500, 60))
        self.assertEqual(report["result"], "FAIL")
        self.assertTrue(any(f.startswith("M1: oczy") for f in report["failed"]), report["failed"])

    def test_small_face_in_the_corner_fails(self):
        report = self.check(make_cutout(), compose(make_cutout(), 0.5, 800, 110))
        self.assertTrue(any(f.startswith("M1: twarz") for f in report["failed"]), report["failed"])

    def test_figure_cut_at_the_right_edge_fails(self):
        report = self.check(make_cutout(), compose(make_cutout(), 0.9, 700, -18))
        self.assertIn("right", report["metrics"]["cut_at_edge"])
        self.assertTrue(any(f.startswith("M3") for f in report["failed"]))

    def test_head_cut_at_the_top_fails(self):
        report = self.check(make_cutout(), compose(make_cutout(), 1.0, 450, -170))
        self.assertIn("top", report["metrics"]["cut_at_edge"])

    def test_upscaled_cutout_fails_m5(self):
        small = make_cutout(size=(500, 700), face=(185, 100, 130, 150), body=(100, 75, 400, 700))
        report = self.check(small, compose(small, 1.8, 500, -36))
        self.assertTrue(any(f.startswith("M5") for f in report["failed"]), report["failed"])
        self.assertGreater(report["metrics"]["cut_scale"], 1.05)

    def test_source_without_alpha_fails_m2(self):
        report = self.check(make_cutout(mode="RGB"), compose(make_cutout(), 0.9, 500, -18))
        self.assertEqual(report["failed"][0][:3], "M2:")
        self.assertEqual(report["metrics"]["cut_mode"], "RGB")

    def test_rgba_with_opaque_background_fails_m2(self):
        report = self.check(make_cutout(opaque=True), compose(make_cutout(), 0.9, 500, -18))
        self.assertTrue(report["failed"][0].startswith("M2: alfa"), report["failed"])
        self.assertEqual(report["metrics"]["cut_transparent_pct"], 0.0)

    def test_no_face_found_fails(self):
        thumb = Image.new("RGB", (W, H), (20, 30, 60))
        report = self.check(make_cutout(), thumb)
        self.assertEqual(report["failed"], ["M1: nie znaleziono twarzy na miniaturze"])

    def test_cli_exit_codes(self):
        self.assertEqual(thumb_check.main(["thumb_check.py"]), 2)
        self.assertEqual(thumb_check.main(["thumb_check.py", str(self.root / "nie.jpg"), str(self.root / "nie.png")]), 2)


class ThumbPreviewTest(unittest.TestCase):
    def test_preview_shows_only_fresh_pass_variants(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cutout = make_cutout()
            cutout.save(root / "cut.png")
            compose(cutout, 0.9, 500, -18).save(root / "A-dobra.png")
            compose(cutout, 0.5, 800, 110).save(root / "B-mala-twarz.png")
            compose(cutout, 0.9, 500, -18).save(root / "C-bez-sprawdzenia.png")
            for name in ("A-dobra.png", "B-mala-twarz.png"):
                thumb_check.run(root / name, root / "cut.png", detect_face=red_box_face)
            (root / "cut.png").rename(root / "cut.source")  # wycinek nie jest wariantem
            target, passed, skipped = thumb_preview.build(root, "test")
            page = target.read_text(encoding="utf-8")
            self.assertEqual([p.name for p, _ in passed], ["A-dobra.png"])
            self.assertIn('<img src="A-dobra.png"', page)
            self.assertNotIn('<img src="B-mala-twarz.png"', page)
            self.assertNotIn('<img src="C-bez-sprawdzenia.png"', page)
            self.assertIn("brak thumb_check", page)

    def test_hash_decides_not_file_times(self):
        """Po git clone/pull obraz bywa nowszy niż raport — liczy się odcisk obrazu, nie czas pliku."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cutout = make_cutout()
            cutout.save(root / "cut.source.png")
            thumb = root / "A.png"
            compose(cutout, 0.9, 500, -18).save(thumb)
            report = thumb_check.run(thumb, root / "cut.source.png", detect_face=red_box_face)
            self.assertEqual(report["image_sha256"], thumb_check.file_sha256(thumb))
            stamp = thumb.with_suffix(".check.json").stat().st_mtime
            os.utime(thumb, (stamp + 10, stamp + 10))
            self.assertTrue(thumb_preview.gate_status(thumb)[0], "ten sam obraz, nowszy czas → nadal PASS")
            compose(cutout, 0.9, 501, -18).save(thumb)
            ok, reason = thumb_preview.gate_status(thumb)
            self.assertFalse(ok)
            self.assertIn("zmieniony po sprawdzeniu", reason)

    def test_old_report_without_hash_falls_back_to_file_times(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cutout = make_cutout()
            cutout.save(root / "cut.source.png")
            thumb = root / "A.png"
            compose(cutout, 0.9, 500, -18).save(thumb)
            thumb_check.run(thumb, root / "cut.source.png", detect_face=red_box_face)
            check = thumb.with_suffix(".check.json")
            old = json.loads(check.read_text(encoding="utf-8"))
            del old["image_sha256"]
            check.write_text(json.dumps(old), encoding="utf-8")
            stamp = check.stat().st_mtime
            os.utime(thumb, (stamp + 10, stamp + 10))
            ok, reason = thumb_preview.gate_status(thumb)
            self.assertFalse(ok)
            self.assertIn("zmieniony po sprawdzeniu", reason)


if __name__ == "__main__":
    unittest.main()
