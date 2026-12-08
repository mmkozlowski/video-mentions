#!/usr/bin/env python3
"""Test regresji kontroli rolek na PRAWDZIWYCH błędach z notatek MK (qa/regression/, qa/cut-errors.jsonl).

Pozytywy: wersje, które MK odrzucił — kontrola MUSI je oflagować we właściwej kategorii.
Negatywy: wersje, które MK zaakceptował — kontrola NIE MOŻE ich zablokować.

  A/B (krawędzie, cięcia) — edge_check.source_cuts() na qa/regression/<id>-<wersja>.segments.json
  C–G (sens, zająknięcia, widoczne cięcie) — qa_review na qa/regression/<id>-<wersja>.transcript.json

Nowa notatka MK typu „Montaż” = nowy wpis w qa/cut-errors.jsonl + przypadek tutaj, w tym samym commicie co poprawka.

  python3 tools/qa_regression.py            # całość (z przeglądem sensu — wolniej)
  python3 tools/qa_regression.py --edges    # tylko A/B
"""
import json
import sys
from pathlib import Path

import edge_check
from sources import PROJECT

QA = PROJECT / "qa"
REG = QA / "regression"

# (klip, wersja, błędy z notatek MK) — każdy błąd = zbiór kategorii, z których DOWOLNA się liczy (notatka MK bywa
# dwuznaczna: „wyrobu wyrwane z kontekstu” to C, ale słowo-poprawka po przejęzyczeniu to też D); wszystkie błędy
# z listy muszą być oflagowane.
POSITIVE = [
    ("r2711-z8", "v2", [{"C", "D"}, {"A"}]),        # „wyrobu wyrwane z kontekstu”; „zbitek” = koniec w następnym słowie
    ("r2711-a8", "v2", [{"A"}]),                     # „urwane przepyta”
    ("r2711-p1", "v2", [{"E", "D"}]),                # „nie wiem, co mówię w 0:30, dziwnie urwane” (falstarty)
    ("r2711-vc3", "v2", [{"A"}]),                    # „wycie…”
    ("r2711-j2", "v2", [{"B"}, {"F"}]),              # „…cie zaczyna się film”; pozycjonowanie bez wyjaśnienia
    ("r2711-a7", "v2", [{"A"}]),                     # „asystent A…”, „asyst…” — oba miejsca: REQUIRED_CUTS
    ("r2711-1", "v2", [{"D"}]),                      # „y cy eee jąknięcie”
]
# a7 ma dwa urwania — oba muszą być oflagowane (cięcie 2 i 6 w źródle 49,15 i 78,59)
REQUIRED_CUTS = {("r2711-a7", "v2"): [49.15, 78.59], ("r2711-a8", "v2"): [147.49], ("r2711-vc3", "v2"): [834.37],
                 ("r2711-z8", "v2"): [461.45], ("r2711-p1", "v2"): [569.82], ("r2711-j2", "v2"): [1118.69]}
NEGATIVE = [("r2711-a2", "v2"), ("r2711-k1", "v2"), ("r2711-v1", "v2"), ("r2711-i1", "v2")]


def edge_categories(clip, version):
    segments = json.load(open(REG / f"{clip}-{version}.segments.json"))
    fails = edge_check.source_cuts(segments)
    cats = {c for f in fails for c in ("A", "B") if f"{c}):" in f}
    return cats, fails


def sense_categories(clip, version):
    import qa_review
    transcript = REG / f"{clip}-{version}.transcript.json"
    if not transcript.exists():
        return None, []
    snap = json.load(open(transcript))
    review = qa_review.review(clip, snap["words"], qa_review.load_examples(exclude=clip), snap["hints"],
                              snap["screens"], snap["splices"], snap.get("fillers", ""))
    return {c for c, item in review["items"].items() if not item["ok"]}, review


def main():
    only_edges = "--edges" in sys.argv
    caught = missed = false_alarms = 0
    for clip, version, expected in POSITIVE:
        cats, fails = edge_categories(clip, version)
        need = REQUIRED_CUTS.get((clip, version), [])
        for t in need:
            if not any(f"{t:.2f} s" in f for f in fails):
                cats.discard("A"); cats.discard("B")
                print(f"   ✗ {clip}: cięcie {t:.2f} s nie oflagowane")
        if not only_edges:
            sense, _ = sense_categories(clip, version)
            cats |= sense or set()
        groups = [g for g in expected if not only_edges or g & {"A", "B"}]
        want = [sorted(g) for g in groups]
        ok = all(g & cats for g in groups)
        caught += ok
        missed += not ok
        print(f"{'✓' if ok else '✗'} {clip} {version}: oczekiwane {sorted(want)}, zgłoszone {sorted(cats)}")
    for clip, version in NEGATIVE:
        cats, fails = edge_categories(clip, version)
        if not only_edges:
            sense, _ = sense_categories(clip, version)
            cats |= sense or set()
        false_alarms += bool(cats)
        print(f"{'✗ FAŁSZYWY ALARM' if cats else '✓'} {clip} {version} (MK: ok): {sorted(cats) or 'bez blokady'}")
        for f in fails:
            print("     ", f)
    print(f"\nwynik: złapane {caught}/{len(POSITIVE)}, fałszywe alarmy {false_alarms}/{len(NEGATIVE)}")
    sys.exit(0 if not missed and not false_alarms else 1)


if __name__ == "__main__":
    main()
