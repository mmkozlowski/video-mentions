"""Skan ścieżki na zakazane utwory (music_scan.py): kopia pod innym dźwiękiem wykryta, obce nagranie nie."""
import unittest

import numpy as np

from music_scan import RATE, best_match, scan


def noise(seconds, seed):
    return np.random.default_rng(seed).standard_normal(int(seconds * RATE))


class MusicScanTest(unittest.TestCase):
    def test_copy_under_louder_sound_is_found_at_its_position(self):
        song, track = noise(6, 1), noise(20, 2) * 2.0
        track[int(12 * RATE):int(18 * RATE)] += song * 0.5   # ok. −12 dB pod głośniejszym dźwiękiem, jak jingiel pod planszą
        start, at, score = max(scan(track, song), key=lambda hit: hit[2])
        self.assertGreater(score, 20)
        self.assertAlmostEqual(at - start, 12.0, places=2)

    def test_unrelated_recording_stays_below_threshold(self):
        hits = scan(noise(20, 3), noise(6, 4))
        self.assertLess(max(hit[2] for hit in hits), 20)

    def test_silent_window_scores_zero(self):
        self.assertEqual(best_match(noise(5, 5), np.zeros(RATE)), (0.0, 0))


if __name__ == "__main__":
    unittest.main()
