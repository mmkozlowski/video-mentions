#!/usr/bin/env python3
"""Przeróbka odcinka z mastera biblioteki, gdy surówki nie ma na dysku (14.12, ep-vacuactiv).

VacuActiv cięto 23.11 bez surówki na tej maszynie — fillers.py nie widział sygnału, więc „eee/yyy” i powtórki
zostały w odcinku (build_clips.py, uwaga z 08.12). Źródłem jest master v1 (już z korektą koloru, 1280×720),
zarejestrowany w sources.py jako osobne źródło. Cięcia podajemy w czasie TEGO mastera; każda krawędź dociąga się
do najcichszego miejsca w ±SNAP s (RMS co 20 ms), żeby nie ciąć w głosce.

Wynik w build/library/<id>/: master.mp4 (bez drugiej korekty koloru), words.json, splices.json, recipe.json,
mapa.json (stary czas → nowy, do przeliczenia teasera i kotwic liczbowych) + wpis w data/external-clips.json.

  python3 tools/episode_recut.py ep-vacuactiv            # cięcia z CUTS niżej
  python3 tools/episode_recut.py ep-vacuactiv --dry      # tylko zakresy i czas
"""
import json
import sys

import cut
from fillers import levels, subtract
from sources import DATA, LIBRARY

SNAP = 0.12

PLANS = {
    "ep-vacuactiv": dict(
        source="vacum", title="Agent AI dla właściciela firmy", origin_words="words-v1.json",
        cuts=[
            # (od, do, co) — czas mastera v1; MK 13.12: „popraw wszystko” (B2/B3 13.12 + decyzje 1–4)
            (0.00, 1.46, "„Eee,” przed „Klient zgłosił się”"),
            (67.08, 68.64, "„yyy,” przed „ograniczony kontekst”"),
            (90.20, 91.50, "„nie, nie, nie,” przed „nieosiągalne”"),
            (92.08, 93.48, "„żeby, żeby to wy-” — zostaje „żeby to wypełnić”"),
            (95.64, 96.98, "„yyy,” po „jednak,”"),
            (145.72, 147.64, "przejęzyczenie „po ten jeden problem,” — zostaje „po ten jeden prompt”"),
            (344.80, 345.48, "falstart „nie,” przed „nie udaje się”"),
            (351.74, 353.78, "„nie, nie są, eee,” — zostaje „też nie kończą się sukcesem”"),
            (354.30, 356.68, "powtórka „sukcesem. I nie kończą się” — zostaje „nie kończą się sukcesem dlatego”"),
            (374.12, 375.24, "„eee” po „powodują,”"),
            (423.90, 424.92, "powtórka „u tego, tego,” — zostaje „wdrożenie tego, u tego kierownika”"),
            (555.10, 559.32, "zdanie urwane „Dostaje też możliwość tworzenia w ogóle dla…” (decyzja 1)"),
            (576.58, 577.36, "„chce,” — zostaje „właściciel wpisuje: utwórz mi zamówienie” (decyzja 3, „SES”)"),
        ],
    ),
}


def snap(t, forward):
    """Najcichsze miejsce w ±SNAP wokół t (dla krawędzi cięcia)."""
    rows = levels(PLAN["source"], max(0.0, t - SNAP), t + SNAP)
    if not rows:
        return t
    return round(min(rows, key=lambda r: (r[1], abs(r[0] - t)))[0], 3)


def remap(t, ranges):
    """Czas starego mastera → nowy (None, gdy t wycięte)."""
    acc = 0.0
    for a, b in ranges:
        if a <= t <= b:
            return round(acc + t - a, 3)
        acc += b - a
    return None


if __name__ == "__main__":
    clip_id = sys.argv[1]
    PLAN = PLANS[clip_id]
    folder = LIBRARY / clip_id
    old_words = json.load(open(folder / PLAN["origin_words"]))
    total = float(cut.subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      str(cut.SOURCES[PLAN["source"]])], capture_output=True, text=True).stdout)
    spans = sorted((snap(a, False) if a > 0 else 0.0, snap(b, True), why) for a, b, why in PLAN["cuts"])
    for a, b, why in spans:
        print(f"  ✂ {a:8.2f}–{b:8.2f} ({b - a:4.2f} s)  {why}")
    ranges = subtract([(0.0, round(total, 3))], [(a, b) for a, b, _ in spans])
    ranges = [r for r in ranges if r[1] - r[0] > 0.05]
    new_total = sum(b - a for a, b in ranges)
    print(f"{clip_id}: {total:.1f} s → {new_total:.1f} s, zakresów {len(ranges)}")
    if "--dry" in sys.argv:
        sys.exit(0)
    cut.COLOR_GRADE = "null"   # master v1 ma już korektę koloru
    clip = {"source": PLAN["source"], "ranges": ranges}
    cut.render(clip, "master", folder / "master.mp4")
    json.dump(cut.words_in(old_words, ranges), open(folder / "words.json", "w"), ensure_ascii=False, indent=0)
    joins = [round(sum(b - a for a, b in ranges[:i]), 3) for i in range(1, len(ranges))]
    json.dump(joins, open(folder / "splices.json", "w"))
    json.dump(clip, open(folder / "recipe.json", "w"))
    json.dump({"ranges": ranges, "cuts": [[a, b, w] for a, b, w in spans]}, open(folder / "mapa.json", "w"),
              ensure_ascii=False, indent=1)
    reg = DATA / "external-clips.json"
    entries = {x["id"]: x for x in json.load(open(reg))}
    base = next(c for c in json.load(open(DATA / "clips.json")) if c["id"] == clip_id)
    entries[clip_id] = {**base, "source": PLAN["source"], "ranges": ranges, "duration": round(new_total, 3),
                        "splices": len(joins), "origin": "tools/episode_recut.py (master v1 — surówki brak na dysku)",
                        "parent": f"{clip_id} (master v1 z 23.11)"}
    reg.write_text(json.dumps([entries[k] for k in sorted(entries)], ensure_ascii=False, indent=1) + "\n")
    print(f"✓ {folder / 'master.mp4'}")
