"""Render hyperframes wczytuje media spoza folderu projektu (19.12, odc. AI 22).

media/face.mp4 to dowiązanie do wspólnego build/library; hyperframes 0.10.52 bez --include-outside-files
renderował czarny obraz bez dźwięku. --no-best-effort zatrzymuje render, gdy media się nie wczytają.

  python3.13 -m unittest test_hf_render_flags
"""
import unittest

from package import hf_command


class HfCommandTest(unittest.TestCase):
    def test_render_includes_outside_files_and_fails_on_missing_media(self):
        cmd = hf_command(["render", ".", "-o", "out.mp4"])
        self.assertIn("--include-outside-files", cmd)
        self.assertIn("--no-best-effort", cmd)

    def test_other_commands_unchanged(self):
        self.assertEqual(hf_command(["check", "."])[-2:], ["check", "."])


if __name__ == "__main__":
    unittest.main()
