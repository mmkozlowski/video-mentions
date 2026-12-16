"""Strażnik bramki B0.5 (splice_guard): krawędź sklejki tylko w prawdziwej ciszy.

Syntetyczne nagranie: 1 s tonu, 0,5 s ciszy, 1 s tonu. Krawędź w środku ciszy zostaje, krawędź w tonie
dociąga się do ciszy, a sklejka z krawędzią w tonie daje ostrzeżenie „krawędź w mowie”. Bez Whispera (listen()).
"""
import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

import splice_guard


def tone_silence_tone(path):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=16000:duration=1",
                    "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=0.5",
                    "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=16000:duration=1",
                    "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1", "-ac", "1", str(path)], check=True)


class SpliceGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.source = Path(cls.tmp.name) / "src.wav"
        tone_silence_tone(cls.source)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_edge_inside_silence_stays(self):
        t, found = splice_guard.snap_to_silence(self.source, 1.25)
        self.assertTrue(found)
        self.assertAlmostEqual(t, 1.25, places=2)

    def test_edge_in_speech_moves_into_silence(self):
        t, found = splice_guard.snap_to_silence(self.source, 0.9)
        self.assertTrue(found)
        self.assertGreaterEqual(t, 1.0)
        self.assertLessEqual(t, 1.5)

    def test_edges_flag_cut_in_speech(self):
        clean = splice_guard.edges(self.source, [(1.2, 1.3)])
        self.assertEqual(clean, [])
        dirty = splice_guard.edges(self.source, [(0.6, 1.3)])
        self.assertTrue(any(p["kind"] == "krawędź w mowie" for p in dirty))

    def test_report_fails_on_lost_word_and_accepts_exception(self):
        fail = [dict(level="fail", kind="zgubione słowo", join=[1.2, 1.3], note="x")]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(splice_guard.report(fail, "t"), 1)
            accepted = splice_guard.accept(fail, [(1.2, "odsłuch: całe")])
            self.assertEqual(splice_guard.report(accepted, "t"), 0)

    def test_joins_of(self):
        self.assertEqual(splice_guard.joins_of([(0, 1), (2, 3), (4, 5)]), [(1, 2), (3, 4)])


if __name__ == "__main__":
    unittest.main()
