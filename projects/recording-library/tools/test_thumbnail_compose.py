"""Testy składacza miniatur: python3.13 -m unittest test_thumbnail_compose (z katalogu tools/).

Łamanie linii sprawdzamy na sztucznej mierze (długość = liczba znaków), więc nie potrzebuje kroju. Pomiar M4 i render
wymagają kroju PlusJakartaSans-800 z katalogu zasobów (~/Youtube Projects/_miniatury) — bez niego te testy są pomijane.
"""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import thumbnail_compose as tc

HAS_FONT = Path(tc.FONT).is_file()
LONG_HOOK = [["OPÓŹNIENIA ", "white"], ["NA PRODUKCJI?", "accent"]]


class LineBreakTest(unittest.TestCase):
    def test_two_lines_are_balanced_by_length(self):
        lines = tc.balanced_two_lines([["DANE SĄ W GŁOWACH NA KARTKACH", "white"]], len)
        self.assertEqual([tc.line_text(line) for line in lines], ["DANE SĄ W GŁOWACH", "NA KARTKACH"])

    def test_break_inside_a_colored_segment_keeps_colors(self):
        lines = tc.balanced_two_lines([["DANE SĄ ", "white"], ["W GŁOWACH NA KARTKACH", "accent"]], len)
        self.assertEqual(lines, [[("DANE SĄ ", "white"), ("W GŁOWACH", "accent")], [("NA KARTKACH", "accent")]])

    def test_word_glued_from_two_colors_is_not_split(self):
        lines = tc.balanced_two_lines([["AB", "white"], ["CDEFGH", "accent"], [" IJ", "white"]], len)
        self.assertEqual([tc.line_text(line) for line in lines], ["ABCDEFGH", "IJ"])

    def test_single_word_cannot_be_broken(self):
        self.assertIsNone(tc.balanced_two_lines([["AUTOMATYZACJA", "white"]], len))


@unittest.skipUnless(HAS_FONT, f"brak kroju {tc.FONT}")
class M4Test(unittest.TestCase):
    def test_two_line_hook_passes_m4_where_one_line_fails(self):
        single = tc.fit_size([[tuple(s) for s in LONG_HOOK]], 955, 150)
        self.assertLess(tc.cap_height(single), tc.M4_MIN_SHARE * tc.H, "jedna linia powinna oblewać M4")
        lines, f, m4 = tc.fit_lines({"words": LONG_HOOK, "text_w": 955, "max_size": 150})
        self.assertEqual(m4["lines"], 2)
        self.assertTrue(m4["ok"], m4)
        self.assertEqual([tc.line_text(line) for line in lines], ["OPÓŹNIENIA", "NA PRODUKCJI?"])

    def test_short_hook_stays_in_one_line(self):
        _, _, m4 = tc.fit_lines({"words": [["10 ", "accent"], ["MINUT", "white"]]})
        self.assertEqual(m4["lines"], 1)
        self.assertTrue(m4["ok"])

    def test_manual_lines_are_kept(self):
        lines, _, m4 = tc.fit_lines({"lines": [[["DANE", "white"]], [["W GŁOWACH?", "accent"]]], "size": 150, "text_w": 860})
        self.assertEqual(m4["lines"], 2)
        self.assertEqual(tc.line_text(lines[1]), "W GŁOWACH?")

    def test_compose_renders_a_two_line_thumbnail(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp)
            Image.new("RGB", (1280, 720), (40, 60, 90)).save(assets / "bg.png")
            original = tc.ASSETS
            tc.ASSETS = assets
            try:
                spec = {"bg": "bg.png", "out": str(assets / "out.jpg"), "words": LONG_HOOK, "accent": "#F5A623",
                        "text_w": 955, "max_size": 150, "kicker": "case study"}
                m4 = tc.compose(spec)
            finally:
                tc.ASSETS = original
            self.assertTrue(m4["ok"])
            with Image.open(assets / "out.jpg") as out:
                self.assertEqual(out.size, (1280, 720))

    def test_main_reads_a_spec_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec_file = Path(tmp) / "specs.json"
            spec_file.write_text(json.dumps([{"bg": "/nonexistent/bg.png", "out": f"{tmp}/x.jpg", "words": LONG_HOOK,
                                              "accent": "#F5A623"}]), encoding="utf-8")
            self.assertEqual(tc.main([str(spec_file)]), 0)
            self.assertFalse((Path(tmp) / "x.jpg").exists())


if __name__ == "__main__":
    unittest.main()
