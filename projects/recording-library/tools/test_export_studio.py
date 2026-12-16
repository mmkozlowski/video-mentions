"""Eksport do Studia scala spis zamiast go nadpisywać (10.12: render szkiców z worktree zbił spis z 81 kart do 36).

  python3.13 -m unittest test_export_studio
"""
import json
import os
import tempfile
import unittest
from pathlib import Path

# Nigdy nie dotykaj prawdziwego wspólnego folderu — moduł liczy ścieżki przy imporcie.
os.environ["STUDIO_SHARED"] = tempfile.mkdtemp(prefix="studio-shared-test-")
import export_studio as ex  # noqa: E402

ORIGIN = {"branch": "test", "commit": "abc1234", "worktree": "/tmp/wt"}


def fmt(name, file):
    return {"format": name, "label": name, "file": f"final/samples/{file}", "versions": []}


def card(card_id, variants=None):
    variants = variants or [{"id": card_id, "label": "bazowy", "formats": [fmt("reels", f"{card_id}__reels-F.mp4")]}]
    return {"id": card_id, "title": card_id, "group": "Seria", "kind": "rolka", "brand": "F", "variants": variants,
            "primary": {"variant": variants[0]["id"], "format": variants[0]["formats"][0]["format"]}}


def video(video_id):
    return {"id": video_id, "title": video_id, "group": "Seria", "kind": "rolka", "file": f"final/samples/{video_id}.mp4"}


class PrimaryVariant(unittest.TestCase):
    def test_anim_variant_becomes_primary(self):
        anim = {"id": "c--anim", "label": "anim", "formats": [fmt("reels", "c--anim__reels-F.mp4")]}
        c = card("c", [card("c")["variants"][0], anim])
        self.assertEqual(ex.primary_of(c), {"variant": "c--anim", "format": "reels"})

    def test_without_anim_base_stays_primary(self):
        extra = {"id": "c--zajawka", "label": "zajawka", "formats": [fmt("feed", "c--zajawka__feed-F.mp4")]}
        c = card("c", [extra, card("c")["variants"][0]])
        self.assertEqual(ex.primary_of(c), {"variant": "c", "format": "reels"})


class ListingFixture(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="studio-export-"))
        self.manifest = self.dir / "projects" / "p" / "exports" / "studio-manifest.json"
        self.manifest_v2 = self.manifest.with_name("studio-manifest-v2.json")
        self.index = self.dir / "studio-index.json"

    def write_current(self, count):
        ex.write_json(self.manifest_v2, {"version": 2, "cards": [card(f"c{n:02d}") for n in range(count)]})
        ex.write_json(self.manifest, {"version": 1, "videos": [video(f"c{n:02d}") for n in range(count)]})
        ex.write_json(self.index, {"version": 1, "projects": [{"id": "inny-projekt", "videos": 5}]})

    def save(self, fresh_ids, **options):
        return ex.merge_and_save([video(i) for i in fresh_ids], [card(i) for i in fresh_ids], ORIGIN, set(),
                                 manifest=self.manifest, manifest_v2=self.manifest_v2, index_file=self.index, **options)

    def cards(self):
        return json.loads(self.manifest_v2.read_text())["cards"]


class PartialWorktree(ListingFixture):
    def test_worktree_with_part_of_renders_keeps_all_cards(self):
        """Sytuacja z 10.12: spis 81 kart, worktree ma 36 renderów (w tym 2 nowe) → 83, nie 36."""
        self.write_current(81)
        fresh = [f"c{n:02d}" for n in range(34)] + ["nowa-1", "nowa-2"]
        self.assertEqual(self.save(fresh), 0)
        ids = [c["id"] for c in self.cards()]
        self.assertEqual(len(ids), 83)
        self.assertEqual(ids[:81], [f"c{n:02d}" for n in range(81)], "stare karty w tej samej kolejności")
        self.assertEqual(ids[81:], ["nowa-1", "nowa-2"])
        self.assertEqual(len(json.loads(self.manifest.read_text())["videos"]), 83)
        index = json.loads(self.index.read_text())
        self.assertEqual([p["id"] for p in index["projects"]], ["inny-projekt", ex.PROJECT.name], "inne projekty zostają")

    def test_card_merges_by_variant_and_format(self):
        """Worktree wyrenderował tylko 9:16 wariantu A — format 4:5 i wariant B zostają z obecnego spisu."""
        old = card("ep", [{"id": "ep", "label": "bazowy", "formats": [fmt("reels", "ep__reels-F.mp4"), fmt("feed", "ep__feed-F.mp4")]},
                          {"id": "ep--b", "label": "b", "formats": [fmt("reels", "ep--b__reels-F.mp4")]}])
        new = card("ep", [{"id": "ep", "label": "bazowy", "formats": [dict(fmt("reels", "ep__reels-F.mp4"), duration=31.5)]}])
        [merged] = ex.merge_cards([old], [new])
        self.assertEqual([v["id"] for v in merged["variants"]], ["ep", "ep--b"])
        formats = merged["variants"][0]["formats"]
        self.assertEqual([f["format"] for f in formats], ["reels", "feed"])
        self.assertEqual(formats[0]["duration"], 31.5, "świeży format zastępuje stary")
        self.assertEqual(merged["primary"], {"variant": "ep", "format": "reels"})

    def test_prune_keeps_only_this_worktree_but_guard_still_applies(self):
        self.write_current(81)
        fresh = [f"c{n:02d}" for n in range(36)]
        self.assertEqual(self.save(fresh, prune=True), 3, "81 → 36 z --prune nadal blokuje bez --allow-shrink")
        self.assertEqual(len(self.cards()), 81)
        self.assertEqual(self.save(fresh, prune=True, allow_shrink=True), 0)
        self.assertEqual(len(self.cards()), 36)

    def test_removed_or_rejected_cards_leave_on_merge(self):
        """Odrzucone w Studiu / usunięte (removed.json) znikają też ze scalonego spisu — to jawna decyzja."""
        merged = ex.merge_cards([card("a"), card("b"), card("c")], [card("a")], drop={"b"})
        self.assertEqual([c["id"] for c in merged], ["a", "c"])
        variant_drop = ex.merge_cards([card("ep", [{"id": "ep", "formats": [fmt("reels", "x")]}, {"id": "ep--b", "formats": [fmt("reels", "y")]}])],
                                      [card("ep", [{"id": "ep", "formats": [fmt("reels", "x")]}])], drop_variants={"ep--b"})
        self.assertEqual([v["id"] for v in variant_drop[0]["variants"]], ["ep"])

    def test_rejected_base_variant_does_not_remove_the_card(self):
        """Próba na kopii 10.12: ch-offers-1 ma odrzucony wariant bazowy (id = id karty), a zajawkę do publikacji —
        karta zostaje z pozostałymi wariantami; karta ze wszystkimi wariantami odrzuconymi znika."""
        old = card("ch", [{"id": "ch--rolki-v5", "formats": [fmt("reels", "a")]}, {"id": "ch--zajawka", "formats": [fmt("reels", "b")]}])
        [kept] = ex.merge_cards([old], [], drop=set(), drop_variants={"ch"})
        self.assertEqual([v["id"] for v in kept["variants"]], ["ch--rolki-v5", "ch--zajawka"])
        self.assertEqual(ex.merge_cards([card("x", [{"id": "x", "formats": [fmt("reels", "c")]}])], [], drop_variants={"x"}), [])
        partial = ex.merge_cards([old], [], drop_variants={"ch--rolki-v5"})
        self.assertEqual(partial[0]["primary"], {"variant": "ch--zajawka", "format": "reels"})


class ShrinkGuard(ListingFixture):
    def test_threshold_is_relative_to_current_listing(self):
        ex.check_shrink("x", 100, 90)            # dokładnie 10% — przechodzi
        ex.check_shrink("x", 0, 0)               # pusty spis — nic do chronienia
        ex.check_shrink("x", 100, 10, allow=True)
        with self.assertRaises(ex.ShrinkRefused):
            ex.check_shrink("x", 100, 89)
        with self.assertRaises(ex.ShrinkRefused):
            ex.check_shrink("x", 81, 36)

    def test_refusal_writes_nothing(self):
        """Odmowa (tu --prune z worktree mającego 5 z 20 kart) → kod 3, spisy i indeks bez zmian, żadnego .bak ani .tmp."""
        self.write_current(20)
        before = {p: p.read_bytes() for p in (self.manifest, self.manifest_v2, self.index)}
        self.assertEqual(self.save([f"c{n:02d}" for n in range(5)], prune=True), 3)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertEqual(sorted(p.name for p in self.dir.rglob("*") if ".bak" in p.name or p.suffix == ".tmp"), [])

    def test_studio_decisions_do_not_trip_the_guard(self):
        """Odrzucenie 5 z 20 kart w Studiu (albo studio_cleanup) to jawna decyzja — zapis przechodzi, karty znikają,
        a spis sprzed zmniejszenia zostaje też w kopii z datą."""
        self.write_current(20)
        drop = {f"c{n:02d}" for n in range(5)}
        code = ex.merge_and_save([], [], ORIGIN, drop, manifest=self.manifest, manifest_v2=self.manifest_v2, index_file=self.index)
        self.assertEqual(code, 0)
        self.assertEqual(len(self.cards()), 15)
        self.assertEqual(len(list(self.manifest_v2.parent.glob("studio-manifest-v2.json.bak-*-przed-zmniejszeniem"))), 1)

    def test_files_removed_from_shared_folder_leave_the_listing(self):
        """Stare wpisy nie zostają w nieskończoność: format bez pliku we wspólnym folderze wypada, karta bez formatów też."""
        root = self.manifest_v2.parent.parent
        self.write_current(3)
        for n in (0, 1):
            target = root / "final" / "samples" / f"c{n:02d}__reels-F.mp4"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"x")
        code = ex.merge_and_save([], [], ORIGIN, set(), manifest=self.manifest, manifest_v2=self.manifest_v2,
                                 index_file=self.index, files_root=root)
        self.assertEqual(code, 0)
        self.assertEqual([c["id"] for c in self.cards()], ["c00", "c01"])

    def test_backup_before_each_write_and_atomic_replace(self):
        self.write_current(3)
        previous = self.manifest_v2.read_text()
        self.assertEqual(self.save(["c00"]), 0)
        self.assertEqual(self.manifest_v2.with_name("studio-manifest-v2.json.bak").read_text(), previous)
        self.assertTrue(self.manifest.with_name("studio-manifest.json.bak").exists())
        self.assertTrue(self.index.with_name("studio-index.json.bak").exists())
        self.assertEqual([p.name for p in self.dir.rglob("*.tmp")], [], "plik tymczasowy przemianowany, nie zostaje")

    def test_unreadable_listing_refuses_unless_allowed(self):
        """Uszkodzony spis nie jest „pusty”: bez --allow-shrink odmowa (kod 3) i plik nietknięty."""
        self.write_current(2)
        self.manifest_v2.write_text("{zepsuty")
        self.assertEqual(self.save(["c00"]), 3)
        self.assertEqual(self.manifest_v2.read_text(), "{zepsuty")
        self.assertEqual(self.save(["c00"], allow_shrink=True), 0)
        self.assertEqual(self.manifest_v2.with_name("studio-manifest-v2.json.bak").read_text(), "{zepsuty")

    def test_corrupt_index_refuses_instead_of_dropping_other_projects(self):
        self.write_current(2)
        self.index.write_text("[")
        self.assertEqual(self.save(["c00"]), 3)
        self.assertEqual(self.index.read_text(), "[")


class Rejections(unittest.TestCase):
    def test_variant_decision_file_counts_as_variant_rejection(self):
        folder = Path(tempfile.mkdtemp(prefix="decisions-"))
        for vid, decision in {"ch-x--b": {"section": "odrzucone"}, "ch-y": {"section": "odrzucone"},
                              "ch-z": {"variants": {"ch-z--c": {"mark": "odrzucony"}}}}.items():
            (folder / f"video-mentions--p--{vid}.json").write_text(json.dumps(decision))
        original = ex.STUDIO_DECISIONS
        ex.STUDIO_DECISIONS = folder
        try:
            cards, variants = ex.studio_rejections("p")
        finally:
            ex.STUDIO_DECISIONS = original
        self.assertEqual(cards, {"ch-x--b", "ch-y"})
        self.assertEqual(variants, {"ch-x--b", "ch-z--c"})


class PackageDoesNotExportByDefault(unittest.TestCase):
    def test_auto_export_is_opt_in(self):
        import contextlib
        import io
        import package
        calls = []
        original = ex.main
        ex.main = lambda argv=None: calls.append(argv) or 0
        saved = os.environ.pop("STUDIO_AUTO_EXPORT", None)
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                package.auto_export()
            self.assertEqual(calls, [])
            self.assertIn("studio_publish.py", out.getvalue())
            with contextlib.redirect_stdout(io.StringIO()):
                package.auto_export(requested=True)
                os.environ["STUDIO_AUTO_EXPORT"] = "1"
                package.auto_export()
            self.assertEqual(calls, [[], []])
        finally:
            ex.main = original
            os.environ.pop("STUDIO_AUTO_EXPORT", None)
            if saved is not None:
                os.environ["STUDIO_AUTO_EXPORT"] = saved


if __name__ == "__main__":
    unittest.main()
