"""python3 -m unittest projects/recording-library/tools/test_studio_merge.py — scalanie spisu Studia (wiersz 34)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from studio_merge import merge_cards  # noqa: E402


def fmt(name, file, **extra):
    return {"format": name, "file": f"final/samples/{file}", **extra}


def card(cid, *variants, primary=None, **extra):
    out = {"id": cid, "title": cid, "group": "g", "kind": "rolka", "variants": list(variants), **extra}
    if primary:
        out["primary"] = primary
    return out


def variant(vid, *formats, **extra):
    return {"id": vid, "label": vid, "formats": list(formats), **extra}


EVERYTHING = lambda rel: True  # noqa: E731


class MergeCards(unittest.TestCase):
    def test_export_from_a_worktree_keeps_cards_it_does_not_know(self):
        """03.12: eksport z cerith wyrzucił rolki o14 — teraz zostają."""
        previous = [card("o14-b1", variant("o14-b1", fmt("reels", "o14-b1__reels-F.mp4"))),
                    card("ep-rezon", variant("ep-rezon", fmt("youtube", "ep-rezon__youtube-F.mp4")))]
        fresh = [card("ep-rezon", variant("ep-rezon", fmt("youtube", "ep-rezon__youtube-F.mp4", duration=410)))]
        merged = merge_cards(previous, fresh, EVERYTHING)
        self.assertEqual([c["id"] for c in merged], ["o14-b1", "ep-rezon"])
        self.assertEqual(merged[1]["variants"][0]["formats"][0]["duration"], 410)

    def test_export_with_two_clips_does_not_shrink_the_list(self):
        """03.12: render w rolki-pamiatki (2 klipy w build/) zbił spis do 2 filmów."""
        previous = [card(f"c{i}", variant(f"c{i}", fmt("reels", f"c{i}.mp4"))) for i in range(10)]
        fresh = [card("c1", variant("c1", fmt("reels", "c1.mp4"))), card("new", variant("new", fmt("reels", "new.mp4")))]
        merged = merge_cards(previous, fresh, EVERYTHING)
        self.assertEqual(len(merged), 11)
        self.assertEqual(merged[-1]["id"], "new")

    def test_variants_and_formats_from_other_worktrees_stay(self):
        previous = [card("ch-a", variant("ch-a", fmt("reels", "a-r.mp4"), fmt("feed", "a-f.mp4")), variant("ch-a--zajawka", fmt("feed", "a-z.mp4")))]
        fresh = [card("ch-a", variant("ch-a", fmt("reels", "a-r2.mp4")))]
        merged = merge_cards(previous, fresh, EVERYTHING)[0]
        self.assertEqual([v["id"] for v in merged["variants"]], ["ch-a", "ch-a--zajawka"])
        self.assertEqual([f["file"] for f in merged["variants"][0]["formats"]], ["final/samples/a-r2.mp4", "final/samples/a-f.mp4"])

    def test_manual_master_fields_and_primary_survive(self):
        """03.12: master1440 ep-rezon dostał 408,1 s zamiast ręcznych 521,6 s, primary wrócił na youtube."""
        master_before = fmt("master1440", "m.mp4", duration=521.6, preview="final/previews/m.mp4", chapters=[{"t": 0, "title": "Start"}])
        previous = [card("ep-rezon", variant("ep-rezon", fmt("youtube", "y.mp4"), master_before), primary={"variant": "ep-rezon", "format": "master1440"})]
        fresh = [card("ep-rezon", variant("ep-rezon", fmt("youtube", "y.mp4"), fmt("master1440", "m.mp4", duration=408.1, preview="final/previews/y.mp4")),
                      primary={"variant": "ep-rezon", "format": "youtube"})]
        merged = merge_cards(previous, fresh, EVERYTHING)[0]
        master = merged["variants"][0]["formats"][1]
        self.assertEqual((master["duration"], master["preview"], master["chapters"]), (521.6, "final/previews/m.mp4", [{"t": 0, "title": "Start"}]))
        self.assertEqual(merged["primary"], {"variant": "ep-rezon", "format": "master1440"})

    def test_rejected_and_missing_files_drop_out(self):
        previous = [card("gone", variant("gone", fmt("reels", "gone.mp4"))),
                    card("kept", variant("kept", fmt("reels", "kept.mp4")), variant("kept--odrzucony", fmt("reels", "rej.mp4")),
                         primary={"variant": "kept--odrzucony", "format": "reels"})]
        merged = merge_cards(previous, [], lambda rel: not rel.endswith("gone.mp4"), rejected={"kept--odrzucony"})
        self.assertEqual([c["id"] for c in merged], ["kept"])
        self.assertEqual([v["id"] for v in merged[0]["variants"]], ["kept"])
        self.assertEqual(merged[0]["primary"], {"variant": "kept", "format": "reels"})

    def test_first_export_without_previous_list(self):
        fresh = [card("a", variant("a", fmt("reels", "a.mp4")), primary={"variant": "a", "format": "reels"})]
        self.assertEqual(merge_cards([], fresh, EVERYTHING), fresh)


if __name__ == "__main__":
    unittest.main()
