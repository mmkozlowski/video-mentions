"""assemble_episode: INTRO_FIRST — przedstawienie przed fragmentami „W tym odcinku”, bez stopklatki (MK 22.12, ep-ai-23)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble_episode import INTRO_FIRST, PLAN, STING, insert_marks, order_opening, teaser_start  # noqa: E402

TEASER = [("teaser", 0.0, 13.77), ("teaser", 13.77, 21.06)]
BODY = [("insert", "ins-intro", 30.0, 0.0), ("episode", 21.06, 500.0), ("insert", "ins-mid", 20.0, 500.0)]


class IntroFirstTest(unittest.TestCase):
    def test_default_teaser_opens_the_film(self):
        segments = order_opening(BODY, TEASER, False)
        self.assertEqual(segments[:2], TEASER)
        self.assertEqual(teaser_start(segments), 0.0)

    def test_intro_first_puts_start_inserts_before_teaser(self):
        segments = order_opening(BODY, TEASER, True)
        self.assertEqual([s[0] for s in segments], ["insert", "teaser", "teaser", "episode", "insert"])
        self.assertEqual(segments[0][1], "ins-intro")
        self.assertAlmostEqual(teaser_start(segments), 30.0)

    def test_teaser_mark_follows_intro(self):
        marks = insert_marks(order_opening(BODY, TEASER, True))
        self.assertEqual([(m["t"], m["id"]) for m in marks[:2]], [(0.0, "ins-intro"), (30.0, "teaser")])

    def test_intro_first_episodes_have_no_freeze_frame(self):
        # MK 20.12: „zatrzymujesz mnie i zaczyna lecieć muzyka, a ja jestem zamrożony”
        for clip_id in INTRO_FIRST:
            inserts = [insert for where, insert in PLAN[clip_id] if where == "START"]
            self.assertNotIn(STING, inserts, clip_id)
            self.assertNotIn("ins-back", inserts, clip_id)


if __name__ == "__main__":
    unittest.main()
