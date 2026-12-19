"""rough_cut.source_segments: zakresy źródła odcinka dla B1 (edge_check.source_cuts) — 19.12, AI 22/23."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import rough_cut  # noqa: E402

WORDS = [{"word": "Audyt,", "start": 10.0, "end": 10.5}, {"word": "konsultacje.", "start": 10.6, "end": 11.4},
         {"word": "Co", "start": 20.1, "end": 20.3}, {"word": "miesiąc", "start": 20.3, "end": 20.8}]


class SourceSegmentsTest(unittest.TestCase):
    def test_segment_has_source_edges_and_neighbour_words(self):
        segments = rough_cut.source_segments(Path("/src.mov"), [(9.8, 11.6), (20.0, 21.0)], WORDS, [])
        self.assertEqual([(s["start"], s["end"]) for s in segments], [(9.8, 11.6), (20.0, 21.0)])
        self.assertEqual(segments[0]["file"], "/src.mov")
        self.assertIsNone(segments[0]["prev_word_end"])
        self.assertEqual(segments[0]["next_word_start"], 20.1)
        self.assertEqual(segments[1]["prev_word_end"], 11.4)
        self.assertEqual([w["word"] for w in segments[1]["words"]], ["Co", "miesiąc"])

    def test_accepted_edge_from_guard_ok_is_marked_verified(self):
        segments = rough_cut.source_segments(Path("/src.mov"), [(9.8, 11.6), (20.0, 21.0)], WORDS,
                                             [[20.1, "start na nagłosie, odsłuchane"]])
        self.assertEqual(segments[1]["verified_start"], "start na nagłosie, odsłuchane")
        self.assertNotIn("verified_end", segments[1])
        self.assertNotIn("verified_start", segments[0])

    def test_thump_reason_marks_segment_thump_as_verified(self):
        segments = rough_cut.source_segments(Path("/src.mov"), [(9.8, 11.6)], WORDS,
                                             [[11.6, "stuk: dźwięczny wygłos, nie blat"]])
        self.assertEqual(segments[0]["verified_thump"], "stuk: dźwięczny wygłos, nie blat")


if __name__ == "__main__":
    unittest.main()


class FrameExactTest(unittest.TestCase):
    """19.12: długość zakresu mastera = całe klatki, inaczej concat dokłada przerwy w dźwięku i oś rośnie."""

    def test_lengths_are_whole_frames(self):
        from rough_cut import frame_exact
        for x, y in frame_exact([(10.0, 12.345), (20.5, 20.52), (100.11, 160.0)]):
            frames = (y - x) * 30
            self.assertAlmostEqual(frames, round(frames), places=3)

    def test_end_moves_at_most_half_a_frame(self):
        from rough_cut import frame_exact
        for (x0, y0), (x1, y1) in zip([(10.0, 12.345), (3.3, 7.77)], frame_exact([(10.0, 12.345), (3.3, 7.77)])):
            self.assertEqual(x0, x1)
            self.assertLessEqual(abs(y1 - y0), 1 / 60 + 1e-9)


class FrameExactLoudnessTest(unittest.TestCase):
    def test_picks_quieter_frame_boundary(self):
        from rough_cut import frame_exact
        # 10,0–12,345: granice 12,3333 i 12,3667; głośno po 12,35 (nagłos następnego słowa) → wcześniejsza
        (x, y), = frame_exact([(10.0, 12.345)], loudness=lambda t: -20.0 if t > 12.35 else -60.0)
        self.assertAlmostEqual(y, 10.0 + 70 / 30, places=5)
        (x, y), = frame_exact([(10.0, 12.345)], loudness=lambda t: -20.0 if t < 12.34 else -60.0)
        self.assertAlmostEqual(y, 10.0 + 71 / 30, places=5)


class FrameExactFloatTest(unittest.TestCase):
    def test_whole_frames_stay_put(self):
        from rough_cut import frame_exact
        self.assertEqual(frame_exact([(1684.12, 1685.52)], loudness=lambda t: -60.0 if t > 1685.53 else -20.0),
                         [(1684.12, 1685.52)])


class MasterDriftTest(unittest.TestCase):
    """19.12: master dłuższy od sumy zakresów (przerwy w dźwięku na sklejkach) zatrzymuje budowę."""

    def test_detects_longer_timeline(self):
        import subprocess, tempfile
        from rough_cut import master_drift
        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp) / "c.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=64x64:r=30:d=2",
                            "-f", "lavfi", "-i", "sine=duration=2", "-c:v", "libx264", "-c:a", "aac", "-shortest",
                            str(clip)], check=True)
            self.assertIsNone(master_drift(clip, 2.0))
            self.assertIsNotNone(master_drift(clip, 1.5))
