"""assemble_episode: AI 22/23 — hak na 0:00, przedstawienie po nim, bez stopklatki (MK 22.12, utrzymanie widza)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble_episode import PLAN, STING, TEASERS  # noqa: E402

HOOK_FIRST = ("ep-ai-22", "ep-ai-23")


class HookFirstTest(unittest.TestCase):
    def test_hook_opens_the_film(self):
        # fragmenty „W tym odcinku” startują od 0,0 s gotowego filmu — wynik/problem z tytułu do 0:15
        for clip_id in HOOK_FIRST:
            self.assertTrue(TEASERS.get(clip_id), clip_id)

    def test_intro_after_hook_without_freeze_frame(self):
        # MK 20.12: „zatrzymujesz mnie i zaczyna lecieć muzyka, a ja jestem zamrożony”
        for clip_id in HOOK_FIRST:
            start = [insert for where, insert in PLAN[clip_id] if where == "START"]
            self.assertEqual(start, ["ins-intro", "ins-back"], clip_id)
            self.assertNotIn(STING, start, clip_id)


if __name__ == "__main__":
    unittest.main()
