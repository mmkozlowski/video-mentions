"""Weryfikator okładek na małych obrazach generowanych w teście: python3.13 -m unittest test_cover_verify (z tools/).

Nic nie czyta z prawdziwego Studia ani wspólnego folderu: STUDIO_SHARED i STUDIO_VAULT wskazują katalogi tymczasowe,
karty Studia podaje --cards-json, thumb_check jest podstawiany.
"""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ["STUDIO_SHARED"] = tempfile.mkdtemp(prefix="cover-verify-shared-")
os.environ["STUDIO_VAULT"] = tempfile.mkdtemp(prefix="cover-verify-vault-")
from PIL import Image, ImageDraw  # noqa: E402

import cover_verify as cv  # noqa: E402

CUT = "/Users/mac/Youtube Projects/Mój ryj/wyciete-2026-12/mk-gest-cut.png"


def flat_thumb(path, size=(1280, 720), busy_corner=False):
    img = Image.new("RGB", size, (30, 30, 40))
    draw = ImageDraw.Draw(img)
    draw.rectangle((100, 100, 500, 300), fill=(245, 166, 35))
    if busy_corner:
        for x in range(size[0] - 200, size[0], 6):
            draw.line((x, size[1] - 80, x, size[1]), fill=(255, 255, 255), width=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, quality=90)
    return path


def gate_report(cover, result="PASS", failed=(), cut=CUT, sha=None):
    report = {"result": result, "failed": list(failed), "cut": cut, "image_sha256": sha or cv.file_sha256(cover),
              "metrics": {"eyes_pct": 37.5, "face_width_pct": 19.0, "cut_transparent_pct": 60.0, "cut_scale": 0.9}}
    Path(cover).with_suffix(".check.json").write_text(json.dumps(report), encoding="utf-8")
    return report


def by_id(report):
    return {c["id"]: c for c in report["checks"]}


def timed(*pairs):
    return [(word, at) for word, at in pairs]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()


class WordsTest(Fixture):
    def test_inflected_words_and_spelled_numbers_count_as_spoken(self):
        spoken = [(t, None) for t in cv.tokens("No i przepisuje te zamówień z Excela, cztery dni, a teraz piętnaście minut")]
        result = cv.words_check("A3", "Przepisujesz zamówienia z Excela? 4 dni → 15 minut", spoken)
        self.assertTrue(result["ok"], result)

    def test_word_not_in_recording_fails_with_the_missing_word(self):
        spoken = [(t, None) for t in cv.tokens("przepisujesz zamówienia z excela")]
        result = cv.words_check("A3", "Przepisujesz zamówienia z Excela? Oszczędzisz 90%", spoken)
        self.assertFalse(result["ok"])
        self.assertEqual(result["evidence"]["missing"], ["oszczędzisz", "90"])

    def test_short_word_is_not_matched_by_a_longer_one(self):
        self.assertFalse(cv.same_word("sto", "stopień"))
        self.assertTrue(cv.same_word("pól", "pola"))
        self.assertTrue(cv.same_word("kody", "kodów"))
        self.assertFalse(cv.same_word("kot", "kod"))

    def test_m9_counts_only_the_first_minute(self):
        spoken = timed(("osiem", 5.0), ("wdrożeń", 5.4), ("oferta", 80.0))
        self.assertTrue(cv.words_check("M9", "8 wdrożeń", spoken, 60)["ok"])
        late = cv.words_check("M9", "8 wdrożeń oferta", spoken, 60)
        self.assertFalse(late["ok"])
        self.assertEqual(late["evidence"]["missing"], ["oferta"])
        self.assertEqual(late["evidence"]["found"][0]["at"], 5.0)

    def test_without_transcript_or_text_the_check_is_left_to_the_agent(self):
        self.assertIsNone(cv.words_check("A3", "Coś?", [])["ok"])
        self.assertIsNone(cv.words_check("A3", "", [("coś", None)])["ok"])

    def test_clip_transcript_maps_source_times_onto_the_cut(self):
        data = self.root / "data"
        (data / "transcripts").mkdir(parents=True)
        (data / "transcripts" / "src.json").write_text(json.dumps({"segments": [{"words": [
            {"word": " Ile", "start": 10.0}, {"word": " pól", "start": 10.4}, {"word": " wycięte", "start": 12.0},
            {"word": " na", "start": 20.0}, {"word": " start?", "start": 20.3}]}]}), encoding="utf-8")
        (data / "clips.json").write_text(json.dumps([{"id": "o99", "source": "src", "ranges": [[10.0, 11.0], [20.0, 21.0]]}]), encoding="utf-8")
        spoken, source = cv.clip_transcript("o99", data)
        self.assertEqual(spoken, [("ile", 0.0), ("pól", 0.4), ("na", 1.0), ("start", 1.3)])
        self.assertIn("src.json", source)


class ImageTest(Fixture):
    def test_m8_passes_on_empty_corner_and_flags_a_busy_one_for_the_eye(self):
        self.assertTrue(cv.m8_check(flat_thumb(self.root / "a.jpg"))["ok"])
        busy = cv.m8_check(flat_thumb(self.root / "b.jpg", busy_corner=True))
        self.assertIsNone(busy["ok"])
        self.assertIn("ocenić okiem", busy["detail"])

    def test_m8_fails_on_wrong_size(self):
        result = cv.m8_check(flat_thumb(self.root / "c.jpg", size=(1080, 1920)))
        self.assertFalse(result["ok"])
        self.assertIn("1080×1920", result["detail"])

    def test_gate_pass_for_this_very_image(self):
        cover = flat_thumb(self.root / "m.jpg")
        gate_report(cover)
        checks, _ = cv.gate_checks(cover)
        self.assertTrue(all(c["ok"] for c in checks), checks)

    def test_gate_of_another_image_version_fails_all_three(self):
        cover = flat_thumb(self.root / "m.jpg")
        gate_report(cover, sha="0" * 64)
        checks, _ = cv.gate_checks(cover)
        self.assertEqual([c["ok"] for c in checks], [False, False, False])
        self.assertIn("innej wersji", checks[0]["detail"])

    def test_gate_failures_land_on_their_items_and_cut_from_outside_mk_folder_fails_m2(self):
        cover = flat_thumb(self.root / "m.jpg")
        gate_report(cover, result="FAIL", failed=["M1: oczy na 45% wysokości (wymóg 35–40%)", "M5: wycinek powiększony ×1.30"],
                    cut="/tmp/nasz-wycinek.png")
        checks = {c["id"]: c for c in cv.gate_checks(cover)[0]}
        self.assertFalse(checks["M1"]["ok"])
        self.assertFalse(checks["M2"]["ok"])
        self.assertIn("spoza", checks["M2"]["detail"])
        self.assertFalse(checks["M5"]["ok"])

    def test_missing_gate_with_cut_runs_thumb_check(self):
        cover = flat_thumb(self.root / "m.jpg")
        calls = []
        fake = lambda c, cut: calls.append(cut) or gate_report(c)
        checks, _ = cv.gate_checks(cover, cut="cut.png", run_thumb_check=fake)
        self.assertEqual(calls, ["cut.png"])
        self.assertTrue(all(c["ok"] for c in checks))


class FreshnessTest(Fixture):
    def test_cover_older_than_the_reel_fails_a6(self):
        cover, video = flat_thumb(self.root / "x__cover.jpg"), self.root / "x.mp4"
        video.write_bytes(b"v")
        os.utime(cover, (1_000_000, 1_000_000))
        os.utime(video, (2_000_000, 2_000_000))
        self.assertFalse(cv.a6_check(cover, video)["ok"])
        os.utime(cover, (2_000_100, 2_000_100))
        self.assertTrue(cv.a6_check(cover, video)["ok"])

    def test_newer_version_in_studio_history_fails_a6(self):
        cover = flat_thumb(self.root / "x__cover.jpg")
        os.utime(cover, (1_000_000, 1_000_000))
        self.assertFalse(cv.a6_check(cover, None, [{"at": "2026-12-16T10:00:00"}])["ok"])

    def test_without_video_and_history_a6_is_left_open(self):
        self.assertIsNone(cv.a6_check(flat_thumb(self.root / "x__cover.jpg"))["ok"])

    def older_cover(self):
        cover, video = flat_thumb(self.root / "x__cover.jpg"), self.root / "x.mp4"
        video.write_bytes(b"v")
        os.utime(cover, (1_000_000, 1_000_000))
        os.utime(video, (2_000_000, 2_000_000))
        return cover, video

    def test_older_cover_with_hook_in_new_transcript_passes_a6_with_date_warning(self):
        cover, video = self.older_cover()
        spoken = [(t, None) for t in cv.tokens("okazało się, że dane są w głowach, na kartkach, na mailach i niestety")]
        result = cv.a6_check(cover, video, (), "DANE SĄ W GŁOWACH, NA KARTKACH NA MAILACH?", spoken)
        self.assertTrue(result["ok"], result["detail"])
        self.assertTrue(result["evidence"]["date_warning"])
        self.assertIn("starsza", result["detail"])

    def test_older_cover_with_hook_missing_from_new_transcript_fails_a6(self):
        cover, video = self.older_cover()
        spoken = [(t, None) for t in cv.tokens("agent AI musi mieć skąd te dane pobierać, fundamenty pod AI")]
        result = cv.a6_check(cover, video, (), "DANE SĄ W GŁOWACH, NA KARTKACH NA MAILACH?", spoken)
        self.assertFalse(result["ok"])

    def test_hook_match_ignores_case_punctuation_diacritics_and_an_inserted_word(self):
        cover, video = self.older_cover()
        spoken = [(t, None) for t in cv.tokens("ten chat w pewnym momencie przestaje pamietac moje wytyczne")]
        result = cv.a6_check(cover, video, (), "CZAT PRZESTAJE PAMIĘTAĆ WYTYCZNE?", spoken)
        self.assertTrue(result["ok"], result["detail"])
        self.assertEqual(result["evidence"]["missing"], ["czat"])

    def test_scattered_hook_words_do_not_count_as_the_phrase(self):
        cover, video = self.older_cover()
        spoken = [(t, None) for t in cv.tokens("dane leżą gdzieś daleko, a potem długo, długo nic, w głowach pracowników")]
        self.assertFalse(cv.a6_check(cover, video, (), "DANE W GŁOWACH", spoken)["ok"])

    def test_without_transcript_a6_falls_back_to_dates_with_a_note(self):
        cover, video = self.older_cover()
        result = cv.a6_check(cover, video, (), "DANE W GŁOWACH", [])
        self.assertFalse(result["ok"])
        self.assertIn("brak transkryptu", result["detail"])


def studio_cards(shared_project, vault):
    return {"cards": [
        {"key": "video-mentions--recording-library--o99", "id": "o99", "project": "recording-library", "kind": "rolka",
         "title": "Pola na start", "group": "BOM", "primary": {"variant": "o99--anim", "format": "reels"},
         "variants": [{"id": "o99--anim", "hook": "Ile pól na start?", "formats": [
             {"format": "reels", "file": "final/samples/o99--anim__reels-F.mp4", "thumb": "final/thumbs/o99--anim__cover.jpg",
              "versions": [{"at": "2026-01-01T10:00:00"}]}]}]},
        {"key": "video-mentions--recording-library--o98", "id": "o98", "kind": "rolka", "title": "Bez okładki",
         "primary": {"variant": "o98", "format": "reels"},
         "variants": [{"id": "o98", "formats": [{"format": "reels", "file": "final/samples/o98.mp4", "thumb": "final/thumbs/o98.jpg"}]}]},
        {"key": "video-mentions--recording-library--ep-x", "id": "ep-x", "kind": "odcinek", "title": "Odcinek X",
         "primary": {"variant": "ep-x", "format": "yt"}, "variants": [],
         "episode": {"titles": [{"text": "8 wdrożeń Open Mercato"}], "chosenTitle": 0,
                     "thumbs": [{"text": "bez obrazu"}, {"text": "Co dały firmom?", "image": "marketing/content/assets/yt/ep-x/A.jpg"}]}},
    ]}


class CardTest(Fixture):
    def setUp(self):
        super().setUp()
        self.shared, self.vault = cv.SHARED, cv.VAULT   # inne moduły testów też ustawiają STUDIO_SHARED
        self.cards_file = self.root / "cards.json"
        listed = studio_cards(self.shared, self.vault)
        # spis v2 we wspólnym folderze ma ścieżki; karta z /api/videos ich nie ma (tylko thumbUrl)
        manifest = self.shared / "projects/recording-library/exports/studio-manifest-v2.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"cards": [c for c in listed["cards"] if c["kind"] == "rolka"]}), encoding="utf-8")
        for card in listed["cards"]:
            for variant in card["variants"]:
                variant["formats"] = [{"format": f["format"], "thumbUrl": "/media/…"} for f in variant["formats"]]
        self.cards_file.write_text(json.dumps(listed), encoding="utf-8")
        self.cards = listed["cards"]

    def test_reel_card_resolves_to_the_attached_cover_and_its_hook(self):
        target = cv.resolve_card(cv.find_card(self.cards, "o99"))
        self.assertEqual(target["slot"], "o99/o99--anim/reels")
        self.assertEqual(target["cover"], self.shared / "projects/recording-library/final/thumbs/o99--anim__cover.jpg")
        self.assertEqual(target["cover_text"], "Ile pól na start?")
        self.assertEqual(target["clip"], "o99")

    def test_frame_thumbnail_is_not_a_cover(self):
        self.assertIsNone(cv.resolve_card(cv.find_card(self.cards, "video-mentions--recording-library--o98")))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cv.main(["card", "o98", "--cards-json", str(self.cards_file)]), 3)

    def test_episode_card_takes_the_thumb_with_an_image(self):
        target = cv.resolve_card(cv.find_card(self.cards, "ep-x"))
        self.assertEqual(target["slot"], "ep-x/thumb:marketing/content/assets/yt/ep-x/A.jpg")
        self.assertEqual(target["title"], "8 wdrożeń Open Mercato")

    def test_cli_reel_card_all_automatic_checks_pass(self):
        cover = flat_thumb(self.shared / "projects/recording-library/final/thumbs/o99--anim__cover.jpg", size=(1080, 1920))
        transcript = self.root / "t.txt"
        transcript.write_text("Ile pól potrzebujesz na start? Mniej niż myślisz.", encoding="utf-8")
        self.assertTrue(cover.exists())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = cv.main(["card", "o99", "--cards-json", str(self.cards_file), "--transcript", str(transcript)])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(json.loads(out.getvalue())["slot"], "o99/o99--anim/reels")

    def test_episode_report_lists_visual_items_and_hints(self):
        cover = flat_thumb(self.vault / "marketing/content/assets/yt/ep-x/A.jpg")
        gate_report(cover)
        transcript = self.root / "t.json"
        transcript.write_text(json.dumps([{"word": "Co", "start": 1}, {"word": "dały", "start": 1.2}, {"word": "firmom", "start": 1.5}]), encoding="utf-8")
        report = cv.verify(cv.resolve_card(cv.find_card(self.cards, "ep-x")), transcript=str(transcript))
        self.assertTrue(report["auto_ok"], report["checks"])
        self.assertEqual([c["id"] for c in report["checks"]], ["M1", "M2", "M5", "M8", "M9"])
        self.assertEqual(report["needs_visual"], ["M3", "M4", "M6", "M7", "M10", "C1", "C2", "C3", "C4"])
        self.assertIn("M4: hasło ma 3 słów (wymóg 3–8)", report["hints"])
        self.assertEqual(cv.exit_code(report), 0)

    def test_forbidden_word_fails_c2(self):
        cover = flat_thumb(self.root / "r__cover.jpg", size=(1080, 1920))
        target = {"kind": "rolka", "slot": "s", "cover": cover, "clip": "", "versions": []}
        report = cv.verify(target, cover_text="Autonomiczny agent z Make?", transcript=None, data_dir=self.root)
        self.assertFalse(by_id(report)["C2"]["ok"])
        self.assertNotIn("C2", report["needs_visual"])
        self.assertEqual(cv.exit_code(report), 1)


class AttemptsTest(Fixture):
    def test_first_fail_returns_second_fail_of_a_fixed_cover_goes_to_mk(self):
        state = self.root / "state.json"
        first = cv.record("o99/x/reels", "sha1", "fail", ["A1: teza"], state_file=state)
        self.assertEqual(first["action"], "return_to_production")
        again = cv.record("o99/x/reels", "sha1", "fail", ["A1: teza"], state_file=state)
        self.assertTrue(again["repeat"], "ta sama wersja drugi raz — nie liczy się jako poprawka")
        self.assertEqual(again["action"], "return_to_production")
        second = cv.record("o99/x/reels", "sha2", "fail", ["A2: brak rzeczy"], state_file=state)
        self.assertEqual(second["action"], "escalate_to_mk")
        self.assertEqual(second["previous_failed_version"]["sha256"], "sha1")

    def test_pass_resets_the_counter(self):
        state = self.root / "state.json"
        cv.record("s", "a", "fail", state_file=state)
        self.assertEqual(cv.record("s", "b", "pass", state_file=state)["action"], "publish")
        self.assertEqual(cv.record("s", "c", "fail", state_file=state)["action"], "return_to_production")


class TabTest(unittest.TestCase):
    def test_production_tab_prefers_the_visible_one(self):
        listing = json.dumps({"result": {"terminals": [
            {"handle": "term_team", "worktreePath": "/Users/mac/orca/workspaces/Obsidian Vault/team"},
            {"handle": "term_old", "worktreePath": "/Users/mac/orca/workspaces/video-mentions/cmo-produkcja-wideo", "orphaned": True},
            {"handle": "term_live", "worktreePath": "/Users/mac/orca/workspaces/video-mentions/cmo-produkcja-wideo"},
        ]}})
        self.assertEqual(cv.production_tab(listing), "term_live")
        self.assertIsNone(cv.production_tab(json.dumps({"result": []})))


if __name__ == "__main__":
    unittest.main()
