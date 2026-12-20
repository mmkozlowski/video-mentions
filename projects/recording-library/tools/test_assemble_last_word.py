"""assemble_episode: słowa dopisane przez Whispera na planszy końcowej nie liczą się jako mowa (20.12, ep-ai-22)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble_episode import last_spoken_end  # noqa: E402


class LastSpokenEndTest(unittest.TestCase):
    def test_ignores_words_after_content_end(self):
        words = [{"word": " roku?", "start": 1145.24, "end": 1146.42},
                 {"word": " Dziękuje", "start": 1148.9, "end": 1149.12},
                 {"word": " oglądanie.", "start": 1149.14, "end": 1149.34}]
        self.assertEqual(last_spoken_end(words, 1146.97), 1146.42)

    def test_empty(self):
        self.assertEqual(last_spoken_end([], 10.0), 0.0)


if __name__ == "__main__":
    unittest.main()
