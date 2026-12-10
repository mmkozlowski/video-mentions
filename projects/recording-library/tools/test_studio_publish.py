"""Testy historii wersji w studio_publish: python3 -m unittest test_studio_publish (z katalogu tools/)."""
import os
import tempfile
import unittest
from pathlib import Path

from studio_publish import format_versions


def version(file, at, commit="abc1234"):
    return {"branch": "mmkozlowski/x", "commit": commit, "file": file, "at": at}


class FormatVersionsTest(unittest.TestCase):
    def test_suffix_change_f_to_g_keeps_history_and_adds_new_render(self):
        f1 = version("ep-bom__youtube-F.mp4", "2026-12-09T17:05:35")
        f2 = version("ep-bom__youtube-F.mp4", "2026-12-10T11:00:00")
        g1 = version("ep-bom__youtube-G.mp4", "2026-12-10T15:30:00")
        entry = {"file": "final/samples/ep-bom__youtube-F.mp4", "versions": [f2, f1]}
        # Rejestr po nazwie pliku: dla G tylko nowy wpis.
        result = format_versions(entry, [g1], "/nie/ma")
        self.assertEqual(result, [g1, f2, f1], "trzy wersje, najnowsza pierwsza — Studio pokaże G jako v3")

    def test_same_name_republish_does_not_duplicate(self):
        f1 = version("ep-bom__youtube-F.mp4", "2026-12-09T17:05:35")
        f2 = version("ep-bom__youtube-F.mp4", "2026-12-10T11:00:00")
        entry = {"file": "final/samples/ep-bom__youtube-F.mp4", "versions": [f1]}
        self.assertEqual(format_versions(entry, [f2, f1], "/nie/ma"), [f2, f1])

    def test_previous_file_without_entry_counts_as_a_version(self):
        # ep-bom: render A dopisany do spisu ręcznie (versions: []), potem F przez studio_publish.
        with tempfile.TemporaryDirectory() as samples:
            old = Path(samples) / "ep-bom__youtube-A.mp4"
            old.write_bytes(b"x")
            stamp = 1764534720  # 30.11.2025 — dowolna chwila przed publikacją F
            os.utime(old, (stamp, stamp))
            f1 = version("ep-bom__youtube-F.mp4", "2026-12-09T17:05:35")
            result = format_versions({"file": "final/samples/ep-bom__youtube-A.mp4", "versions": []}, [f1], samples)
        self.assertEqual([v["file"] for v in result], ["ep-bom__youtube-F.mp4", "ep-bom__youtube-A.mp4"], "A = v1, F = v2")
        self.assertTrue(result[1]["at"] < f1["at"])

    def test_new_format_starts_from_the_ledger(self):
        f1 = version("o14-b1__reels-F.mp4", "2026-12-09T10:00:00")
        self.assertEqual(format_versions({"format": "reels", "label": "Rolka"}, [f1], "/nie/ma"), [f1])


if __name__ == "__main__":
    unittest.main()
