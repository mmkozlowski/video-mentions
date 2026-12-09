"""Eksport odcinka 14 do biblioteki → bramki B1–B3 działają na odcinku jak na rolce (09.12).

Z out/odcinek14-<prio>-parts.json (ujęcia w kolejności) buduje build/library/ep-bom/:
  master.mp4    → dowiązanie do gotowego odcinka (out/odcinek14-<prio>.mp4)
  segments.json → każde ujęcie mowy z nagrania źródłowego: file/start/end/prev_word_end/next_word_start/words
                  (edge_check.source_cuts + thumps na KAŻDYM cięciu)
  splices.json  → czasy cięć w gotowym pliku
  episode.json  → chapters [{t, title}], inserts [{t, id, label, length}] (format spisu Studia jak ep-8-wdrozen),
                  łączniki, teksty plansz (H znaczniki robocze), listy z odsłanianiem (I), ekrany systemu
                  z przybliżeniami (J), zmiany formy (rytm)

  python3.13 episode14_export.py [AB]
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edl_odcinek14 as E
import episode14_plan as PL
import build_graphics as G
from episode14_gate import VERIFIED
from render_rough import CAM, words

LIB = Path("/Users/mac/orca/workspaces/video-mentions/rolki-odcinek14/projects/recording-library/build/library")
CLIP = "ep-bom"
SHOT = re.compile(r"^(?P<bid>.+?)-(?P<i>\d+)-(?P<s>\d+\.\d+)-(?P<e>\d+\.\d+)-(?P<tag>[^-]+)-z")
TEASER = re.compile(r"^teaser-\d+-(?P<src>bom\d)-(?P<s>\d+\.\d+)-(?P<e>\d+\.\d+)(-z[\d.]+)?\.mp4$")
INSERT_IDS = {"teaser": ("teaser", "w tym odcinku (fragmenty)"), "sting": ("jingle-sting", "jingle (stopklatka)"),
              "intro": ("ins-intro", "przedstawienie + powrót do tematu"), "mid": ("ins-mid", "zaproszenie na konsultację"),
              "subscribe": ("ins-yt-sub", "plansza Subskrybuj"), "bye": ("ins-bye", "do zobaczenia"),
              "endcard": ("endcard", "plansza końcowa")}


def seg(src, s, e, t, block, ws):
    before = [w for w in ws if w["end"] <= s + 0.02]
    after = [w for w in ws if w["start"] >= e - 0.02]
    extra = {}
    if VERIFIED.get((src, round(s, 2))):
        extra["verified_start"] = VERIFIED[(src, round(s, 2))]
    # stuk zweryfikowany w oknie ±0,35 s od krawędzi (czas stuku ≠ czas krawędzi)
    near = [why for (vs, vt), why in VERIFIED.items() if vs == src and "stuk" in why and (s <= vt <= s + 0.35 or e - 0.35 <= vt <= e)]
    if near:
        extra["verified_thump"] = near[0]
    if VERIFIED.get((src, round(e, 2))):
        extra["verified_end"] = VERIFIED[(src, round(e, 2))]
    return dict(**extra, file=str(CAM[src]), start=s, end=e, t=round(t, 2), block=block, src=src,
                prev_word_end=before[-1]["end"] if before else None, next_word_start=after[0]["start"] if after else None,
                words=[dict(start=w["start"], end=w["end"]) for w in ws if w["end"] > s - 0.5 and w["start"] < e + 0.5])


def main(prio="AB"):
    out = HERE / "out"
    parts = json.loads((out / f"odcinek14-{prio}-parts.json").read_text())
    starts = parts["starts"]
    W = {k: words(k) for k in ("bom3", "bom4")}
    src_of = {b["id"]: b["src"] for b in E.BLOCKS}
    segments, splices, chapters, inserts, forms = [], [], [], [], []
    # teaser
    t = starts["teaser"]
    for line in (out / "ep-common" / "teaser-raw.txt").read_text().splitlines():
        name = Path(line.split("'")[1]).name
        m = TEASER.match(name)
        segments.append(seg(m["src"], float(m["s"]), float(m["e"]), t, "teaser", W[m["src"]]))
        t += float(m["e"]) - float(m["s"])
    # treść
    t = starts["body1"]
    numbers = {bid: k + 1 for k, bid in enumerate(PL.CHAPTERS)}
    insert_pending = True   # pierwsze ujęcie treści stoi po przedstawieniu
    for k, (path, bid, d) in enumerate(parts["shots"]):
        if k == parts["mid_idx"]:
            t = starts["body2"]
        if bid.startswith("conn-") or k == parts["mid_idx"]:
            insert_pending = True
        if bid.startswith("conn-"):
            title = PL.CHAPTERS[bid[5:]]
            chapters.append(dict(t=round(t, 1), title=title))
            inserts.append(dict(t=round(t, 1), id=f"lacznik-{numbers[bid[5:]]}", label=f"łącznik rozdziału: {title}", length=round(d, 1)))
            forms.append(dict(t=round(t, 2), kind="łącznik"))
        else:
            m = SHOT.match(Path(path).name)
            src = src_of[bid]
            segments.append(seg(src, float(m["s"]), float(m["e"]), t, bid, W[src]))
            if insert_pending:
                segments[-1]["after_insert"] = True
                insert_pending = False
            if splices:
                pass
            splices.append(round(t, 2))
            # zmiany formy: ekran ↔ kamera, dodatki (plansze, przebitki, przybliżenia)
            forms.append(dict(t=round(t, 2), kind="ekran" if m["tag"] != "cam" else "kamera"))
            for w in PL.EXTRAS.get(bid, []):
                if float(m["s"]) <= w["a"] < float(m["e"]):
                    forms.append(dict(t=round(t + w["a"] - float(m["s"]), 2), kind=w["kind"], what=w.get("name", "")))
        t += d
    bye_t = starts["bye"]
    segments.append(seg(PL.BYE[0], PL.BYE[1], PL.BYE[2], bye_t, "bye", W[PL.BYE[0]]))
    segments[-1]["after_insert"] = True
    for name in ("teaser", "sting", "intro", "mid", "subscribe", "bye", "endcard"):
        nxt = [v for v in starts.values() if v > starts[name]]
        length = (min(nxt) if nxt else parts["total"]) - starts[name]
        inserts.append(dict(t=round(starts[name], 1), id=INSERT_IDS[name][0], label=INSERT_IDS[name][1], length=round(length, 1)))
        forms.append(dict(t=round(starts[name], 2), kind="wstawka"))
    chapters = [dict(t=0.0, title="W tym odcinku"), dict(t=round(starts["sting"], 1), title="Wstęp")] + chapters
    inserts.sort(key=lambda x: x["t"]); forms.sort(key=lambda x: x["t"])
    # teksty plansz użytych w planie (H): HTML grafik bez znaczników
    used = {w.get("name") for v in PL.EXTRAS.values() for w in v if w.get("name")}
    texts = []
    for name in sorted(used):
        body = G.GRAPHICS.get(name) or ""
        texts += [x.strip() for x in re.sub("<[^>]+>", "\n", body).split("\n") if x.strip()]
    # listy (I): plansze z odsłanianiem — każdy punkt ma swój czas (split_steps); lista bez stanów -r<k> = bez `at`
    lists = []
    for name, (_, _, items) in G.REVEAL.items():
        # split_steps: <name>-r0 = nic ostrego, -r<k> = k punktów, pełny <name> = ostatni punkt
        stages = {w["name"] for v in PL.EXTRAS.values() for w in v if str(w.get("name", "")).startswith(name)}
        sharp = lambda k: (f"{name}-r{k + 1}" in stages) if k < len(items) - 1 else (name in stages and f"{name}-r0" in stages)
        lists.append(dict(name=name, items=[dict(text=i, at=sharp(k) or None) for k, i in enumerate(items)]))
    lib = LIB / CLIP
    lib.mkdir(parents=True, exist_ok=True)
    master = lib / "master.mp4"
    master.unlink(missing_ok=True)
    master.symlink_to(out / f"odcinek14-{prio}.mp4")
    (lib / "segments.json").write_text(json.dumps(segments, ensure_ascii=False, indent=1))
    (lib / "splices.json").write_text(json.dumps(splices[1:], indent=1))
    (lib / "episode.json").write_text(json.dumps(dict(
        id=CLIP, file=str(out / f"odcinek14-{prio}.mp4"), total=parts["total"], chapters=chapters, inserts=inserts,
        screen_texts=texts, lists=lists, forms=forms,
        zooms=[dict(block=b, at=t0, element=el) for b, pts in PL.ZOOM_POINTS.items() for t0, _, _, _, el in pts]),
        ensure_ascii=False, indent=1))
    print(f"✓ {lib}: {len(segments)} ujęć, {len(chapters)} rozdziałów, {len(inserts)} wstawek")
    return lib


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "AB")
