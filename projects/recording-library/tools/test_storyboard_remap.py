"""storyboard_remap: czasy planszy po zmianie cięć mastera (19.12, ep-ai-22 — 30 plansz spadło na jedną chwilę).

  python3.13 -m unittest test_storyboard_remap
"""
import unittest

from storyboard_remap import remap_board, remap_time

# zajawka z 300 s źródła stoi PRZED treścią od 10 s — zakresy źródła nie idą po kolei
OLD = [[300.0, 305.0], [10.0, 20.0], [30.0, 40.0]]
NEW = [[300.0, 305.0], [10.0, 14.0], [16.0, 20.0], [30.0, 40.0]]   # wycięte 14–16 s źródła


class RemapTimeTest(unittest.TestCase):
    def test_teaser_unchanged(self):
        self.assertEqual(remap_time(2.0, OLD, NEW), 2.0)

    def test_after_cut_shifts_back(self):
        # 18 s źródła: stara oś 5 + 8 = 13, nowa 5 + 4 + 2 = 11
        self.assertEqual(remap_time(13.0, OLD, NEW), 11.0)

    def test_non_monotonic_ranges_do_not_collapse(self):
        # 35 s źródła: stara oś 5 + 10 + 5 = 20, nowa 18
        self.assertEqual(remap_time(20.0, OLD, NEW), 18.0)

    def test_time_inside_cut_moves_to_next_range(self):
        # 15 s źródła wycięte → początek zakresu od 16 s (nowa oś 9)
        self.assertEqual(remap_time(10.0, OLD, NEW), 9.0)

    def test_boundary_belongs_to_range_starting_there(self):
        old = [[10.0, 20.0], [50.0, 60.0]]
        new = [[10.0, 18.0], [50.0, 60.0]]      # koniec pierwszego zakresu skrócony
        # 10 s osi = początek zakresu od 50 s → w nowej osi 8 s, nie „koniec pierwszego” bez odpowiednika
        self.assertEqual(remap_time(10.0, old, new), 8.0)


    def test_just_past_frame_snapped_end_stays_at_end(self):
        # koniec 20,0 → 19,98 (pełna klatka); 19,99 s źródła daje koniec zakresu, nie ValueError
        snapped = [[300.0, 305.0], [10.0, 19.98], [60.0, 70.0]]
        self.assertEqual(remap_time(14.99, OLD, snapped), 14.98)


class RemapBoardTest(unittest.TestCase):
    def test_items_and_until_follow(self):
        board = {"events": [{"at": 13.0, "until": 20.0, "items": [{"at": 13.0}, {"at": "słowo"}]}]}
        remap_board(board, OLD, NEW)
        ev = board["events"][0]
        self.assertEqual((ev["at"], ev["until"], ev["items"][0]["at"], ev["items"][1]["at"]), (11.0, 18.0, 11.0, "słowo"))


if __name__ == "__main__":
    unittest.main()
