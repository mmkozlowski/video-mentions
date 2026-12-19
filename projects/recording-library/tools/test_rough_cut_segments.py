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
