"""Strażnik muzyki (18.12.2026): render przechodzi tylko z utworami z MUSIC_ALLOWED w package.py.

Skąd: drugie roszczenie Content ID na utwór z Pixabay. 10.11 „The Mountain” (We Are Era Music AB), 18.12 odcinek
VacuActiv: „Technology Corporate Digital…” (Jonas Blakewood), wpuszczony jako „jingiel” jingle-odcinek-startup.mp3,
czyli ten sam plik Pixabay pod nową nazwą. Test pilnuje nazwy, treści (sha256) i każdego miejsca, z którego
storyboard albo kod bierze muzykę.

  python3.13 -m unittest test_music_allowlist
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import package as P
import assemble_episode as A

STORYBOARDS = P.PROJECT / "packaging" / "storyboards"
AUDIO_SUFFIXES = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")


def storyboard_music(board):
    """Wszystkie pliki muzyki, które storyboard wskazuje: tło, jingiel, warstwy dźwięku rolki --anim."""
    found = []
    if isinstance(board.get("music"), str):
        found.append(P.MUSIC_DIR / board["music"])
    if isinstance(board.get("jingle"), str):
        found.append(P.MUSIC_DIR / board["jingle"])
    motion = board.get("motion")
    if isinstance(motion, dict):
        layers = list(motion.get("sound_layers", []))
        if isinstance(motion.get("jingle"), dict):
            layers.append(motion["jingle"])
        found += [P.PROJECT / layer["file"] for layer in layers]
    return found


class AllowlistTest(unittest.TestCase):
    def test_every_allowed_file_exists_with_matching_content(self):
        for key, (origin, added, digest) in P.MUSIC_ALLOWED.items():
            with self.subTest(key=key):
                self.assertTrue(origin and added and len(digest) == 16, "pochodzenie, data i sha256 przy każdym utworze")
                self.assertEqual(P.require_licensed_music(P.ASSETS_DIR / key), P.ASSETS_DIR / key)

    def test_no_tracked_music_outside_allowlist(self):
        tracked = subprocess.run(["git", "ls-files", "assets/music", "assets/jingle"], cwd=P.PROJECT,
                                 capture_output=True, text=True, check=True).stdout.split()
        audio = {Path(f).relative_to("assets").as_posix() for f in tracked if f.lower().endswith(AUDIO_SUFFIXES)}
        self.assertEqual(audio - set(P.MUSIC_ALLOWED), set(), "plik muzyki w repo bez wpisu w MUSIC_ALLOWED")

    def test_blocked_pixabay_names_stop_with_reason(self):
        for name in ["jonasblakewood-technology-startup-533868.mp3", "the-mountain-technology-562622.mp3",
                     "jingle-odcinek-startup.mp3", "_tez_dobre_verclub_music-technology-550887.mp3"]:
            with self.subTest(name=name), self.assertRaises(P.UnlicensedMusic) as stop:
                P.require_licensed_music(P.MUSIC_DIR / name)
            self.assertIn("Pixabay" if "odcinek" not in name else "jonasblakewood", str(stop.exception))

    def test_unknown_file_stops(self):
        with self.assertRaises(P.UnlicensedMusic) as stop:
            P.require_licensed_music(P.MUSIC_DIR / "nowy-utwor.mp3")
        self.assertIn("MUSIC_ALLOWED", str(stop.exception))

    def test_swapped_content_under_allowed_name_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_assets = Path(tmp) / "assets"
            (fake_assets / "music").mkdir(parents=True)
            shutil.copy(P.MUSIC_DIR / "tlo2.mp3", fake_assets / "music" / "tlo.mp3")   # inny utwór pod dozwoloną nazwą
            original = P.ASSETS_DIR
            P.ASSETS_DIR = fake_assets
            try:
                with self.assertRaises(P.UnlicensedMusic) as stop:
                    P.require_licensed_music(fake_assets / "music" / "tlo.mp3")
            finally:
                P.ASSETS_DIR = original
        self.assertIn("inną treść", str(stop.exception))

    def test_storyboard_override_stops_render(self):
        with self.assertRaises(P.UnlicensedMusic):
            P.music_plan({"music": "jonasblakewood-technology-startup-533868.mp3"}, 30.0)
        with self.assertRaises(P.UnlicensedMusic):
            P.music_plan({"jingle": "jingle-odcinek-startup.mp3"}, 30.0)

    def test_default_is_generated_music(self):
        origin = P.MUSIC_ALLOWED["music/" + P.MUSIC_DEFAULT][0]
        self.assertIn("ElevenLabs", origin, "domyślne tło = muzyka generowana, Biblioteka YouTube tylko zapas")
        self.assertEqual(P.music_plan({}, 30.0)["file"], P.MUSIC_DIR / P.MUSIC_DEFAULT)

    def test_episode_sting_and_teaser_are_allowed(self):
        P.require_licensed_music(A.STING_FILE)
        P.require_licensed_music(A.TEASER_MUSIC)

    def test_every_storyboard_uses_allowed_music(self):
        for path in sorted(STORYBOARDS.glob("*.json")):
            board = json.loads(path.read_text())
            for track in storyboard_music(board):
                with self.subTest(storyboard=path.name, track=track.name):
                    P.require_licensed_music(track)


if __name__ == "__main__":
    unittest.main()
