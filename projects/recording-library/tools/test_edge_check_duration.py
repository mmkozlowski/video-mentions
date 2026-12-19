"""edge_check liczy wycinek końca od osi czasu ścieżki dźwięku, nie od liczby próbek PCM (19.12, ep-ai-22)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_check  # noqa: E402


class StreamDurationTest(unittest.TestCase):
    def test_reads_audio_stream_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp) / "tone.m4a"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1.5",
                            "-c:a", "aac", str(clip)], check=True)
            self.assertAlmostEqual(edge_check.stream_duration(clip), 1.5, delta=0.05)

    def test_missing_file_gives_none(self):
        self.assertIsNone(edge_check.stream_duration(Path("/nonexistent/clip.mp4")))


if __name__ == "__main__":
    unittest.main()
