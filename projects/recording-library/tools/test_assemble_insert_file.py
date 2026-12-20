"""assemble_episode.insert_file: wstawka z worktree, a gdy retencja ją usunęła — ze wspólnego folderu Studia (20.12)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble_episode import insert_file  # noqa: E402


class InsertFileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.local, self.shared = root / "worktree", root / "shared"
        self.local.mkdir()
        self.shared.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_prefers_worktree_copy(self):
        (self.local / "ins-mid__youtube-F.mp4").write_bytes(b"local")
        (self.shared / "ins-mid__youtube-F.mp4").write_bytes(b"shared")
        self.assertEqual(insert_file("ins-mid", self.local, self.shared), self.local / "ins-mid__youtube-F.mp4")

    def test_falls_back_to_shared_folder(self):
        (self.shared / "ins-outro__youtube-F.mp4").write_bytes(b"shared")
        self.assertEqual(insert_file("ins-outro", self.local, self.shared), self.shared / "ins-outro__youtube-F.mp4")

    def test_missing_everywhere_returns_worktree_path(self):
        self.assertEqual(insert_file("ins-yt-sub", self.local, self.shared), self.local / "ins-yt-sub__youtube-F.mp4")


if __name__ == "__main__":
    unittest.main()
