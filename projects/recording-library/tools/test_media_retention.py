"""Retencja i jedna kopia mediów (16.12): wersje, kopie spisów, duplikaty w worktree, półprodukty build/, finały do
YouTube w masters/, scalanie build/library do wspólnego folderu, okładka przeżywa eksport.

  python3.13 -m unittest test_media_retention
"""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

# Nigdy nie dotykaj prawdziwego wspólnego folderu — moduły liczą ścieżki przy imporcie.
os.environ["STUDIO_SHARED"] = tempfile.mkdtemp(prefix="studio-shared-test-")
import export_studio as ex  # noqa: E402
import media_link as ml  # noqa: E402
import media_retention as mr  # noqa: E402

DAY = 86400


def touch(path, size=10, age_days=0.0):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    t = time.time() - age_days * DAY
    os.utime(path, (t, t))
    return path


class Fixture(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="retention-"))
        self.shared = self.root / "shared"
        self.out = self.shared / "projects" / "recording-library"
        self.project = self.root / "wt" / "projects" / "recording-library"
        self.studio = self.root / "studio"
        self.now = time.time()


class VersionsTest(Fixture):
    def test_keeps_newest_versions_also_for_films_missing_from_manifest(self):
        for stamp in ("20261201-1000", "20261202-1000", "20261203-1000", "20261204-1000"):
            touch(self.out / "versions" / "ep-x__youtube-F--with-inserts" / f"{stamp}.mp4")
        removed = [p.name for p, _, _ in mr.rule_versions(self.out, keep=2)]
        self.assertEqual(removed, ["20261202-1000.mp4", "20261201-1000.mp4"])

    def test_published_episode_keeps_one_version(self):
        for stamp in ("20261201-1000", "20261202-1000"):
            touch(self.out / "versions" / "ep-doram__youtube-F--with-inserts" / f"{stamp}.mp4")
        (self.studio / "episodes").mkdir(parents=True)
        (self.studio / "episodes" / "ep-doram.json").write_text(json.dumps({"status": "opublikowany"}))
        removals, _ = mr.plan(self.shared, [], self.studio, self.now)
        self.assertEqual([p.name for p, rule, _ in removals if rule == "versions"], ["20261201-1000.mp4"])

    def test_backups_keep_newest(self):
        for n in range(4):
            touch(self.out / "exports" / f"studio-manifest-v2.json.bak-2026-12-0{n + 1}", age_days=4 - n)
        touch(self.out / "exports" / "studio-manifest-v2.json")
        removed = sorted(p.name for p, _, _ in mr.rule_backups(self.out, self.shared, keep=2))
        self.assertEqual(removed, ["studio-manifest-v2.json.bak-2026-12-01", "studio-manifest-v2.json.bak-2026-12-02"])


class WorktreeTest(Fixture):
    def test_duplicates_and_older_versions_go_new_work_stays(self):
        touch(self.out / "final" / "samples" / "a__reels-F.mp4", size=111, age_days=1)
        touch(self.out / "final" / "samples" / "b__reels-F.mp4", size=222, age_days=1)
        samples = self.project / "final" / "samples"
        touch(samples / "a__reels-F.mp4", size=111, age_days=3)          # kopia
        touch(samples / "b__reels-F.mp4", size=999, age_days=3)          # starsza od Studia
        touch(samples / "c__reels-F.mp4", size=333, age_days=3)          # tylko tu — zostaje
        touch(samples / "d__reels-F.mp4", size=111, age_days=0.5)        # świeże — zostaje (GRACE)
        found = sorted(p.name for p, _, _ in mr.rule_worktree_duplicates(samples, self.out, self.now, grace=2))
        self.assertEqual(found, ["a__reels-F.mp4", "b__reels-F.mp4"])

    def test_same_size_other_name_is_not_a_copy(self):
        """Code review 16.12: sam rozmiar zgodny z cudzą wersją nie robi z pliku kopii."""
        touch(self.out / "versions" / "y__youtube-S" / "20261201-1200.mp4", size=777, age_days=5)
        samples = self.project / "final" / "samples"
        touch(samples / "x__reels-F.mp4", size=777, age_days=5)
        self.assertEqual(mr.rule_worktree_duplicates(samples, self.out, self.now, grace=2), [])

    def test_build_protects_library_work_and_plans(self):
        build = self.project / "build"
        touch(build / "library" / "clip" / "master.mp4", age_days=30)
        touch(build / "work" / "final-words.json", age_days=30)
        touch(build / "packaging" / "clip" / "render.mp4", age_days=30)
        touch(build / "packaging" / "clip" / "index.html", age_days=30)
        touch(build / "rough-cuts" / "ai-22.edl", age_days=30)
        touch(build / "rough-cuts" / "ai-22--robocze.mp4", age_days=1)
        touch(build / "broll-real" / "slupsk.mp4", age_days=30)          # źródło storyboardu — zostaje
        touch(build / "klocki" / "system-moduly-16x9.mp4", age_days=30)  # jw.
        found = [p.relative_to(build).as_posix() for p, _, _ in mr.rule_build(build, self.now, days=7)]
        self.assertEqual(found, ["packaging/clip/render.mp4"])

    def test_master_moves_once_newer_wins(self):
        old = touch(self.root / "wt1" / "final" / "samples" / f"ep-x{mr.PUBLISHED_MASTER}", size=5, age_days=5)
        new = touch(self.root / "wt2" / "final" / "samples" / f"ep-x{mr.PUBLISHED_MASTER}", size=6, age_days=1)
        moves = mr.rule_masters(new.parent, self.out) + mr.rule_masters(old.parent, self.out)
        mr.apply([], moves, self.shared)
        master = self.out / "masters" / new.name
        self.assertEqual(master.stat().st_size, 6)
        self.assertFalse(new.exists())
        self.assertFalse(old.exists())
        log = [json.loads(line) for line in open(self.shared / "retention-log.jsonl")]
        self.assertEqual([e["action"] for e in log], ["move", "delete"])


class LinkTest(Fixture):
    def test_merges_per_clip_newest_wins_and_links(self):
        touch(self.out / "build" / "library" / "clip-a" / "master.mp4", size=1, age_days=5)
        touch(self.out / "build" / "library" / "clip-b" / "master.mp4", size=2, age_days=1)
        local = self.project / "build" / "library"
        touch(local / "clip-a" / "master.mp4", size=3, age_days=1)       # nowszy → zastępuje wspólny
        touch(local / "clip-b" / "master.mp4", size=4, age_days=5)       # starszy → usunięty
        touch(local / "clip-c" / "segments.json", size=5)                # nowy → przeniesiony
        ml.link(self.project, self.shared, apply=True, out=lambda *_: None)
        lib = self.out / "build" / "library"
        self.assertTrue(local.is_symlink())
        self.assertEqual((lib / "clip-a" / "master.mp4").stat().st_size, 3)
        self.assertEqual((lib / "clip-b" / "master.mp4").stat().st_size, 2)
        self.assertTrue((lib / "clip-c" / "segments.json").exists())
        self.assertTrue((self.project / "build" / "work").is_symlink())
        self.assertTrue(ml.linked(self.project, self.shared))

    def test_work_merges_per_file_not_whole_final_words(self):
        """16.12 (sesja cmo): nowszy lokalny final-words/ nie może zastąpić całego wspólnego — tylko swoje pliki."""
        shared_fw = self.out / "build" / "work" / "final-words"
        touch(shared_fw / "ep-doram.json", size=1, age_days=5)
        touch(shared_fw / "ep-rezon.json", size=2, age_days=5)
        local_fw = self.project / "build" / "work" / "final-words"
        touch(local_fw / "ep-doram.json", size=3, age_days=1)            # nowszy → zastępuje
        touch(local_fw / "ep-vacuactiv.json", size=4, age_days=1)        # nowy → przeniesiony
        touch(self.project / "build" / "library" / "clip" / "m.mp4")
        ml.link(self.project, self.shared, apply=True, out=lambda *_: None)
        self.assertEqual((shared_fw / "ep-doram.json").stat().st_size, 3)
        self.assertEqual((shared_fw / "ep-rezon.json").stat().st_size, 2)
        self.assertTrue((shared_fw / "ep-vacuactiv.json").exists())
        self.assertTrue((self.project / "build" / "work").is_symlink())

    def test_symlink_to_other_worktree_moves_its_clips(self):
        """Code review 16.12: link do cudzego worktree przy pustym wspólnym nie może zostawić pustej biblioteki."""
        other = self.root / "wt-b" / "projects" / "recording-library" / "build" / "library"
        touch(other / "clip-a" / "master.mp4", size=9)
        local = self.project / "build" / "library"
        local.parent.mkdir(parents=True)
        local.symlink_to(other)
        ml.link(self.project, self.shared, apply=True, out=lambda *_: None)
        shared = self.out / "build" / "library"
        self.assertEqual((shared / "clip-a" / "master.mp4").stat().st_size, 9)
        self.assertEqual(local.resolve(), shared.resolve())
        self.assertTrue(other.is_symlink())                               # tamten worktree dalej widzi klipy
        self.assertTrue((other / "clip-a" / "master.mp4").exists())

    def test_preview_changes_nothing(self):
        local = touch(self.project / "build" / "library" / "clip-a" / "master.mp4")
        ml.link(self.project, self.shared, apply=False, out=lambda *_: None)
        self.assertTrue(local.exists())
        self.assertFalse((self.project / "build" / "library").is_symlink())


class ExportTest(unittest.TestCase):
    def test_cover_survives_export(self):
        def card(thumb):
            return {"id": "c", "variants": [{"id": "c--anim", "formats": [{"format": "reels", "thumb": thumb}]}]}
        merged = ex.merge_cards([card("final/thumbs/c--anim__cover.jpg")], [card("final/thumbs/c--anim__reels-F.jpg")])
        self.assertEqual(merged[0]["variants"][0]["formats"][0]["thumb"], "final/thumbs/c--anim__cover.jpg")

    def test_publish_caps_versions(self):
        root = Path(tempfile.mkdtemp(prefix="publish-"))
        film = "clip__reels-F"
        for stamp in ("20261201-1000", "20261202-1000"):
            touch(ex.VERSIONS / film / f"{stamp}.mp4")
        touch(ex.SAMPLES / f"{film}.mp4", size=1, age_days=1)
        video = touch(root / f"{film}.mp4", size=2)
        ex.publish(video, {"branch": "t", "commit": "c", "worktree": "w"})
        self.assertEqual(len(list((ex.VERSIONS / film).iterdir())), ex.KEEP_VERSIONS)


if __name__ == "__main__":
    unittest.main()
