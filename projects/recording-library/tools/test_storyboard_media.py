"""Strażnik ścieżek mediów w storyboardach (17.12): każda ścieżka do pliku wideo/obrazu/dźwięku w
packaging/storyboards/*.json musi prowadzić do pliku, który istnieje w stabilnym miejscu — w gicie albo we wspólnym
folderze (~/Media/flowbiz-wideo, tools/media_link.py) — i nigdy do worktree.

Skąd: b-roll h01–h18 (assets/broll/hf/video) i build/broll-real, build/screens leżały tylko w worktree cerith, a inne
worktree miały na nie symlinki. Usunięcie cerith położyło 43 storyboardy bez jednego czerwonego testu.

  python3.13 -m unittest test_storyboard_media
"""
import json
import os
import re
import subprocess
import unittest
from pathlib import Path

import media_link as ml
from media_retention import shared_project

PROJECT = ml.PROJECT
REPO = PROJECT.parent.parent
STORYBOARDS = PROJECT / "packaging" / "storyboards"
BRAND = PROJECT / "packaging" / "brand"   # package.py: obrazy kart „site” (img/icon) są względne do brand/
MEDIA_SUFFIXES = (".mp4", ".mov", ".webm", ".m4a", ".mp3", ".wav", ".png", ".jpg", ".jpeg", ".gif", ".svg")
HOME = Path.home()
# Prawdziwy wspólny folder, nie media_retention.SHARED: test_media_retention podmienia STUDIO_SHARED na katalog
# tymczasowy przed importem modułów, a w `unittest discover` importuje się wcześniej niż ten test.
SHARED = Path(os.path.expanduser(os.environ.get("STORYBOARD_MEDIA_SHARED", "~/Media/flowbiz-wideo")))

# Pliki, których 17.12 nie ma nigdzie na dysku: leżały tylko w build/ worktree cerith (usunięty 16.12), w innych
# worktree zostały po nich wiszące symlinki. Nie da się ich odtworzyć narzędziem tego repo (stock/Veo/zdjęcia Słupska,
# nagrania ekranu odc. 14). Lista ma tylko maleć: test pada, gdy pojawi się nowy brak, i gdy plik z listy wróci
# do wspólnego folderu (wtedy usuń go stąd).
KNOWN_LOST = {
    "build/broll-real/slupsk-deptak.mp4", "build/broll-real/slupsk-park.mp4", "build/broll-real/slupsk-ratusz.mp4",
    "build/broll-real/slupsk-ratusz-2.mp4", "build/broll-real/slupsk-skrzyzowanie.mp4",
    "build/broll-real/slupsk-ulica-ratusz.mp4", "build/broll-real/stock-chaos-biuro.mp4",
    "build/broll-real/stock-kod-laptop.mp4", "build/broll-real/stock-przy-biurku.mp4",
    "build/broll-real/stock-zespol-laptop.mp4", "build/broll-real/stock-zmeczona-szefowa.mp4",
    "build/broll-real/veo-excel-stres.mp4", "build/broll-real/veo-stos-dokumentow.mp4",
    "build/broll-real/veo-szwalnia.mp4",
    "build/screens/o14-b1-kalkulator.mp4", "build/screens/o14-b1-poduszka.mp4", "build/screens/o14-b2-brak.mp4",
    "build/screens/o14-b2-dopasuj.mp4", "build/screens/o14-b2-import.mp4", "build/screens/o14-b2-sand.mp4",
    "build/screens/o14-b3-formularz.mp4", "build/screens/o14-s1-split.mp4", "build/screens/o14-s2-split.mp4",
    "build/screens/o14-s3-split.mp4",
}


def media_refs(node):
    """Wszystkie napisy w storyboardzie, które wyglądają na ścieżkę do pliku mediów."""
    if isinstance(node, dict):
        for child in node.values():
            yield from media_refs(child)
    elif isinstance(node, list):
        for child in node:
            yield from media_refs(child)
    elif isinstance(node, str) and "/" in node and node.lower().endswith(MEDIA_SUFFIXES) and "\n" not in node:
        yield node


def is_worktree(path):
    """Worktree Orki, worktree agentów i checkouty gałęzi obok głównego (~/Repo/<repo>-<gałąź>)."""
    text = str(path)
    return (text.startswith(str(HOME / "orca" / "workspaces") + os.sep) or "/.claude/worktrees/" in text
            or re.match(re.escape(str(HOME / "Repo")) + r"/video-mentions-[^/]+/", text) is not None)


def tracked_files():
    out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], capture_output=True, check=True).stdout
    return {REPO / name for name in out.decode().split("\0") if name}


class StoryboardMediaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = shared_project(SHARED, PROJECT.name)
        if not cls.shared.is_dir():
            raise unittest.SkipTest(f"brak wspólnego folderu {cls.shared} (inna maszyna)")
        cls.tracked = tracked_files()
        cls.refs = {}
        for board in sorted(STORYBOARDS.glob("*.json")):
            for src in media_refs(json.loads(board.read_text())):
                cls.refs.setdefault(src, []).append(board.name)

    def resolve(self, src):
        """(plik, problem) — problem None, gdy ścieżka jest stabilna i plik istnieje."""
        if Path(src).is_absolute():
            path = Path(src)
            if is_worktree(path):
                return path, "ścieżka bezwzględna do worktree"
            if not str(path).startswith(str(SHARED) + os.sep):
                return path, "ścieżka bezwzględna spoza wspólnego folderu"
            return path, None if path.is_file() else "brak pliku"
        if ml.linked_prefix(src):
            path = ml.stable_path(src, PROJECT, SHARED)
            if not path.is_file():
                return path, "brak pliku we wspólnym folderze"
            if is_worktree(path.resolve()):
                return path, f"wspólny folder linkuje do worktree ({path.resolve()})"
            return path, None
        for base in (PROJECT, BRAND):
            path = Path(os.path.normpath(base / src))
            if path in self.tracked:
                return path, None
        return PROJECT / src, "plik poza gitem i poza katalogami media_link.LINKED (zostałby tylko w worktree)"

    def test_every_media_path_is_stable_and_exists(self):
        problems = []
        for src, boards in sorted(self.refs.items()):
            if src in KNOWN_LOST:
                continue
            path, problem = self.resolve(src)
            if problem:
                problems.append(f"{src} → {path}: {problem} ({', '.join(boards[:3])}{'…' if len(boards) > 3 else ''})")
        self.assertFalse(problems, "storyboardy wskazują na niestabilne albo brakujące media:\n" + "\n".join(problems))

    def test_known_lost_list_only_shrinks(self):
        back = sorted(src for src in KNOWN_LOST if ml.stable_path(src, PROJECT, SHARED).is_file())
        self.assertFalse(back, f"wróciły do wspólnego folderu — usuń z KNOWN_LOST: {back}")
        unused = sorted(KNOWN_LOST - set(self.refs))
        self.assertFalse(unused, f"żaden storyboard już ich nie używa — usuń z KNOWN_LOST: {unused}")

    def test_linked_dirs_of_this_worktree_point_to_shared(self):
        """Symlink katalogu mediów w tym worktree prowadzi do wspólnego folderu, nie do innego worktree."""
        wrong = [f"{name} → {(PROJECT / name).resolve()}" for name in ml.LINKED
                 if (PROJECT / name).is_symlink() and (PROJECT / name).resolve() != (self.shared / name).resolve()]
        self.assertFalse(wrong, "\n".join(wrong))


class WorktreePatternTest(unittest.TestCase):
    def test_recognises_worktrees_and_shared_folder(self):
        self.assertTrue(is_worktree(HOME / "orca/workspaces/video-mentions/cerith/projects/x/build/broll-real/a.mp4"))
        self.assertTrue(is_worktree(HOME / "Repo/video-mentions-noc-1612/projects/x/a.mp4"))
        self.assertTrue(is_worktree(HOME / "Repo/video-mentions/.claude/worktrees/agent-1/a.mp4"))
        self.assertFalse(is_worktree(HOME / "Repo/video-mentions/projects/x/a.mp4"))
        self.assertFalse(is_worktree(HOME / "Media/flowbiz-wideo/projects/x/assets/broll/hf/video/h01.mp4"))

    def test_stable_path_goes_to_shared_for_linked_dirs_only(self):
        shared = Path("/tmp/shared")
        self.assertEqual(ml.stable_path("assets/broll/hf/video/h01.mp4", PROJECT, shared),
                         shared / "projects" / PROJECT.name / "assets/broll/hf/video/h01.mp4")
        self.assertEqual(ml.stable_path("assets/broll/video/s01.mp4", PROJECT, shared), PROJECT / "assets/broll/video/s01.mp4")
        self.assertIsNone(ml.linked_prefix("assets/broll/hf/stills/a.png"))


if __name__ == "__main__":
    unittest.main()
