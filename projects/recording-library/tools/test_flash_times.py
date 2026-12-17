"""Błyski w rolkach (MK 17.12, item 59): „mogą być, ale tylko przy ewidentnym cięciu, a nie co chwilę”.

package.flash_times decyduje o białym błysku planszy, belce `swipe` i pasie `whip` (motion_samples):
odstęp ≥ FLASH_MIN_GAP, najwyżej FLASH_MAX_REEL na rolkę, `"flash": false/true` w storyboardzie.

  python3.13 -m unittest test_flash_times
"""
import unittest

from package import FLASH_MAX_REEL, FLASH_MIN_GAP, flash_times


class FlashTimesTest(unittest.TestCase):
    def test_whip_on_every_splice_is_thinned_by_gap(self):
        # ch-vacu-2 przed poprawką: whip na każdej sklejce co ~3 s
        self.assertEqual(flash_times([3.95, 7.71, 10.05, 13.4]), [3.95, 13.4])

    def test_limit_per_reel(self):
        many = [i * (FLASH_MIN_GAP + 1) for i in range(10)]
        self.assertEqual(len(flash_times(many)), FLASH_MAX_REEL)

    def test_base_flashes_count_toward_gap_and_limit(self):
        # białe błyski bazy --pion + whip warstwy --anim = jeden budżet na rolkę
        self.assertEqual(flash_times([18.0, 25.0], taken=[20.0]), [])
        self.assertEqual(flash_times([40.0], taken=[1.0, 10.0, 20.0]), [])

    def test_episode_has_gap_but_no_limit(self):
        many = [i * 10.0 for i in range(10)]
        self.assertEqual(flash_times(many, limit=None), many)

    def test_storyboard_override(self):
        cands = [1.0, 2.0, 3.0, 4.0]
        self.assertEqual(flash_times(cands, mode=False), [])
        self.assertEqual(flash_times(cands, mode=True), cands)   # stare zachowanie, jawnie w storyboardzie


if __name__ == "__main__":
    unittest.main()
