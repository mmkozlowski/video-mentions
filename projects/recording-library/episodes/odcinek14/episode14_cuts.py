"""B1 dla odcinka 14: każde cięcie (teaser + treść A+B) sprawdzone na nagraniu źródłowym (edge_check.source_cuts).

Odtwarza plan ujęć dokładnie tak, jak render_episode.py (te same snap(), te same zakresy), bez renderu.
Wynik: lista urwań z czasem w odcinku [mm:ss] + segments JSON (out/odcinek14-AB-segments.json).

  python3.13 episode14_cuts.py [AB|A] [--teaser-only]
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path.home() / "orca/workspaces/video-mentions/rolki-odcinek14/projects/recording-library/tools"))
import edl_odcinek14 as E
import episode14_plan as PL
from render_rough import CAM, words, snap
import edge_check


def segment(ws, src, s, e, a, b):
    before = [w for w in ws if w["end"] <= s + 0.02]
    after = [w for w in ws if w["start"] >= e - 0.02]
    return {"file": str(CAM[src]), "start": round(s, 3), "end": round(e, 3),
            "prev_word_end": before[-1]["end"] if before else None,
            "next_word_start": after[0]["start"] if after else None, "padded": False,
            "src": src, "range": [a, b]}


def plan(prio="AB", teasers=None):
    """Plan BIEŻĄCY (edl + plan + SRC_CUTS), nie zapis starego renderu; czasy w odcinku liczone z długości ujęć,
    stałe kawałki (sting, wstęp, ins-mid) z ostatniego renderu."""
    parts = json.load(open(HERE / "out" / f"odcinek14-{prio}-parts.json"))
    old = parts["starts"]
    fixed_intro = old["body1"] - old["sting"]
    mid_len = old["body2"] - old["mid"]
    cache = {}
    ws_of = lambda src: cache.setdefault(src, words(src))
    out, t = [], 0.0
    if teasers is None and PL.HOOK:
        import episode14_hook as H
        teasers = [H.PIECES[k] for k in H.VARIANTS[PL.HOOK]]
    for j, (src, a, b, _) in enumerate(teasers or PL.TEASERS):
        s, e, _ = (a, b, "") if (teasers or PL.HOOK) else snap(ws_of(src), a, b)
        seg = segment(ws_of(src), src, s, e, a, b); seg.update(part="teaser", block=f"teaser-{j}", t=round(t, 2))
        out.append(seg); t += e - s
    t += fixed_intro
    for blk in E.BLOCKS:
        if blk["prio"] not in prio:
            continue
        for r in blk["ranges"]:
            s0, e0, _ = snap(ws_of(blk["src"]), *r)
            if blk["id"] == "19-cta":
                e0 = min(e0, PL.CTA_END)
            for s, e in PL.split_cuts(blk["src"], s0, e0):
                seg = segment(ws_of(blk["src"]), blk["src"], s, e, r[0], r[1])
                seg.update(part="body", block=blk["id"], t=round(t, 2))
                out.append(seg); t += e - s
        if blk["id"] == PL.MID_AFTER:
            t += mid_len
    return out


def mmss(x):
    return f"{int(x // 60)}:{x % 60:05.2f}"


def check(segments):
    """source_cuts na każdym ujęciu osobno (ujęcia z różnych źródeł) → [(czas w odcinku, opis)]."""
    found = []
    for seg in segments:
        for f in edge_check.source_cuts([seg]):
            at_end = "A)" in f
            local = (seg["end"] - seg["start"]) if at_end else 0.0
            found.append((seg["t"] + local, seg, f.replace("cięcie 1/1 ", "")))
    return found


if __name__ == "__main__":
    prio = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "AB"
    segs = plan(prio)
    if "--teaser-only" in sys.argv:
        segs = [s for s in segs if s["part"] == "teaser"]
    (HERE / "out" / f"odcinek14-{prio}-segments.json").write_text(json.dumps(segs, ensure_ascii=False, indent=1))
    hits = check(segs)
    for t, seg, f in hits:
        print(f"[{mmss(t)}] {seg['block']} ({seg['src']} {seg['start']:.2f}–{seg['end']:.2f}): {f}")
    print(f"\n{len(segs)} ujęć, {len(hits)} zgłoszeń")
