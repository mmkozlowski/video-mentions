"""Clock.at (package.py): fraza złożona z samej interpunkcji nie wywraca renderu (19.12, odc. AI 23).

Tytuł „Stanowisko · narzędzie · zł/mies. · *da się zastąpić?” dzieli się na zdania, a drugie zaczyna się od „·”.
Po normalizacji to pusta fraza — wcześniej pętla wyszukiwania sięgała poza listę słów (IndexError).

  python3.13 -m unittest test_package_clock
"""
import unittest

from package import Clock

WORDS = [{"word": "da", "start": 1.0}, {"word": "się", "start": 1.2}, {"word": "zastąpić?", "start": 1.4}]


class ClockAtTest(unittest.TestCase):
    def test_punctuation_only_phrase_is_not_found(self):
        with self.assertRaises(SystemExit):
            Clock(WORDS, {}).at("·", floor=0.0)

    def test_punctuation_inside_phrase_is_skipped(self):
        self.assertEqual(Clock(WORDS, {}).at("da · się", floor=0.0), 1.0)

    def test_plain_word_still_found(self):
        self.assertEqual(Clock(WORDS, {}).at("zastąpić", floor=0.0), 1.4)


if __name__ == "__main__":
    unittest.main()
