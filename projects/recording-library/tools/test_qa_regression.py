"""B4: przypadek regresji bez zamrożonej transkrypcji (ep-bom-v1) nie wywraca testu — B2/B3 pominięte z ostrzeżeniem.

  python3.13 -m unittest test_qa_regression
"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import qa_regression


class MissingTranscript(unittest.TestCase):
    def setUp(self):
        self.original = qa_regression.REG
        qa_regression.REG = Path(tempfile.mkdtemp(prefix="qa-regression-"))

    def tearDown(self):
        qa_regression.REG = self.original

    def test_b2_and_b3_skip_with_warning_instead_of_crashing(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(qa_regression.sense_categories("ep-bom", "v1"), (None, []))
            self.assertEqual(qa_regression.independent_categories("ep-bom", "v1"), (set(), []))
            self.assertEqual(qa_regression.independent_categories("ep-bom", "v1", fresh=True), (set(), []))
        self.assertIn("ep-bom-v1.transcript.json — B2 pominięta", out.getvalue())
        self.assertIn("ep-bom-v1.transcript.json — B3 pominięta", out.getvalue())

    def test_saved_review_is_still_used_without_transcript(self):
        (qa_regression.REG / "x-v1.review.json").write_text('{"items": {"A": {"ok": false, "time": "1,5"}}}')
        self.assertEqual(qa_regression.independent_categories("x", "v1"), ({"A"}, [("A", 1.5)]))


class RepositoryState(unittest.TestCase):
    def test_ep_bom_case_needs_only_edges(self):
        """Uzasadnienie pominięcia: ep-bom-v1 oczekuje wyłącznie A/B, a segments.json (B1) jest w repo."""
        [expected] = [groups for clip, version, groups in qa_regression.POSITIVE if (clip, version) == ("ep-bom", "v1")]
        self.assertTrue(all(group <= {"A", "B"} for group in expected))
        self.assertTrue((self.repo_reg() / "ep-bom-v1.segments.json").exists())

    @staticmethod
    def repo_reg():
        return Path(qa_regression.__file__).resolve().parent.parent / "qa" / "regression"


if __name__ == "__main__":
    unittest.main()


class FixtureSourcesOutsideScratch(unittest.TestCase):
    """B4 (16.12): przypadek r2711 wskazywał proxy w `27-11/_robocze/proxy/`, a `_robocze/` sprząta się z założenia —
    po porządkach regresja padała na brak pliku. Źródła fixture'ów trzymamy w qa-regression/ wspólnego folderu."""

    def test_no_fixture_points_into_robocze(self):
        bad = []
        for f in sorted(Path(qa_regression.REG).glob("*.json")):
            text = f.read_text()
            if "/_robocze/" in text:
                bad.append(f.name)
        self.assertEqual(bad, [], f"fixture'y regresji wskazują do _robocze/: {bad}")
