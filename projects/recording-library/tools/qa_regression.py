#!/usr/bin/env python3
"""Test regresji kontroli rolek na PRAWDZIWYCH błędach z notatek MK (qa/regression/, qa/cut-errors.jsonl).

Pozytywy: wersje, które MK odrzucił — kontrola MUSI je oflagować we właściwej kategorii.
Negatywy: wersje, które MK zaakceptował — kontrola NIE MOŻE ich zablokować.

  A/B (krawędzie, cięcia) — edge_check.source_cuts() na qa/regression/<id>-<wersja>.segments.json
  C–H (sens, zająknięcia, widoczne cięcie, fakt) — qa_review (B2) na qa/regression/<id>-<wersja>.transcript.json
  A–H niezależnie — qa_independent (B3, świeży kontekst) na zamrożonym pliku v2; wynik qa/regression/<id>-<wersja>.review.json
  Wynik łączny = B1 ∪ B2 ∪ B3 — tak samo, jak bramka studio_publish.

Nowa notatka MK typu „Montaż” = nowy wpis w qa/cut-errors.jsonl + przypadek tutaj, w tym samym commicie co poprawka.

  python3 tools/qa_regression.py            # całość (z przeglądem sensu — wolniej)
  python3 tools/qa_regression.py --edges    # tylko A/B
  python3 tools/qa_regression.py --b2       # bez B3 (B1+B2)
  python3 tools/qa_regression.py --fresh-b3 # B3 od nowa zamiast z zapisanego review.json
"""
import json
import re
import sys
from pathlib import Path

import edge_check
from sources import PROJECT

QA = PROJECT / "qa"
REG = QA / "regression"
SKIPPED = []   # (klip, wersja, bramka) pominięte z braku transkrypcji — pokazane w podsumowaniu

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
    ("ep-bom", "v1", [{"A"}, {"B"}]),                # odcinek 14 (MK 09.12): „czę…” 8:39, „człowie…”, start w „Przejdźmy”, w „Logi”
    ("ep-vibecoding", "v2210", [{"A"}]),             # MK 22.10 3:18 „dziwny przeskok i urwanie”, 3:19 „urywa nagle” („rze…”, „O…”)
]
# a7 ma dwa urwania — oba muszą być oflagowane (cięcie 2 i 6 w źródle 49,15 i 78,59)
REQUIRED_CUTS = {("r2711-a7", "v2"): [49.15, 78.59], ("r2711-a8", "v2"): [147.49], ("r2711-vc3", "v2"): [834.37],
                 ("r2711-z8", "v2"): [461.45], ("r2711-p1", "v2"): [569.82], ("r2711-j2", "v2"): [1118.69],
                 ("ep-bom", "v1"): [1430.35, 1764.03, 819.90, 1585.0], ("ep-vibecoding", "v2210"): [268.95, 272.95]}
# Miejsce błędu w rolce (s, z qa/cut-errors.jsonl t_reel). Zgłoszenie w tym miejscu w INNEJ kategorii też się liczy —
# notatka MK mówi, gdzie coś jest nie tak; etykieta bywa sporna (j2: MK „pozycjonowanie bez wyjaśnienia” = F, a w tym
# samym miejscu jest „trzeci, eee, na pozycjonowanie” = D). Wynik podajemy osobno: kategorią i miejscem.
LOCATIONS = {("r2711-z8", "v2", "CD"): (4.5, 5.5), ("r2711-j2", "v2", "F"): (31.4, 33.4),
             ("r2711-1", "v2", "D"): (30.2, 32.2), ("r2711-p1", "v2", "DE"): (27.0, 33.0)}
NEGATIVE = [("r2711-a2", "v2"), ("r2711-k1", "v2"), ("r2711-v1", "v2"), ("r2711-i1", "v2")]
# Prawdziwe trafienia w rolkach, które MK zatwierdził — reguła D, wyjątek „nie blokuje wstecz” (WYTYCZNE §2, 09.12).
# Zweryfikowane obwiednią i analizą głosu, nie domysłem: liczą się jako zgodne, nie jako fałszywy alarm.
ACCEPTED = {
    ("r2711-v1", "v2"): {"D"},   # „wszyscy, yyy, krótko” — yyy 7,18–7,44 s rolki (równy głos f0≈124 Hz, bez zwarcia „k”)
    ("r2711-i1", "v2"): {"A", "D"},  # „A stworzenie pro…” — cięcie 30,51 s zostawia ~0,12 s „pro” (A);
                                     # „tooo, to jest” — przeciągnięte „to” 0,4 s + powtórka (D)
    ("r2711-k1", "v2"): {"D"},   # „ale nie… ale w bałaganie” — porzucona próba 8,50–9,02 s: po jej wycięciu
                                 # nadal słychać całe „ale w bałaganie” (test wycięcia 09.12)
}


def edge_categories(clip, version):
    segments = json.load(open(REG / f"{clip}-{version}.segments.json"))
    fails = edge_check.source_cuts(segments)
    cats = {c for f in fails for c in ("A", "B") if f"{c}):" in f}
    return cats, fails


def missing_transcript(clip, version, gate):
    """Przypadek bez zamrożonej transkrypcji (np. ep-bom-v1: w repo tylko segments.json, od 7562d70) — B2/B3 nie mają
    na czym pracować. Transkrypcji NIE odtwarzamy z pamięci: pomijamy tę bramkę z ostrzeżeniem, przypadek liczy się
    z tego, co jest (ep-bom-v1 oczekuje tylko A/B, czyli B1 z segments.json)."""
    print(f"   ⚠ {clip} {version}: brak {clip}-{version}.transcript.json — {gate} pominięta")
    SKIPPED.append((clip, version, gate))


def sense_categories(clip, version):
    import qa_review
    transcript = REG / f"{clip}-{version}.transcript.json"
    if not transcript.exists():
        missing_transcript(clip, version, "B2")
        return None, []
    snap = json.load(open(transcript))
    review = qa_review.review(clip, snap["words"], qa_review.load_examples(exclude=clip), snap["hints"],
                              snap["screens"], snap["splices"], snap.get("fillers", ""))
    return {c for c, item in review["items"].items() if not item["ok"]}, review


def times_of(items):
    out = []
    for cat, item in items.items():
        if item.get("ok"):
            continue
        for found in re.findall(r"\d+(?:[.,]\d+)?", str(item.get("time") or "")):
            out.append((cat, float(found.replace(",", "."))))
    return out


def independent_categories(clip, version, fresh=False):
    import qa_independent
    saved = REG / f"{clip}-{version}.review.json"
    transcript = REG / f"{clip}-{version}.transcript.json"
    if (fresh or not saved.exists()) and not transcript.exists():
        if not saved.exists():
            missing_transcript(clip, version, "B3")
            return set(), []
        print(f"   ⚠ {clip} {version}: --fresh-b3 bez transkrypcji — B3 z zapisanego {saved.name}")
        fresh = False
    if fresh or not saved.exists():
        snap = json.load(open(REG / f"{clip}-{version}.transcript.json"))
        media = Path("/Users/mac/Media/flowbiz-wideo/projects/recording-library/qa-regression") / f"{clip}-{version}.mp4"
        result = qa_independent.review(clip, media, words=snap["words"], cuts=snap["splices"], screens=snap["screens"])
        saved.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    result = json.load(open(saved))
    return {c for c, item in result["items"].items() if not item["ok"]}, times_of(result["items"])


def flagged(clip, version, only_edges, with_b3, fresh):
    cats, fails = edge_categories(clip, version)
    where = []
    if not only_edges:
        sense, review = sense_categories(clip, version)
        cats |= sense or set()
        where += times_of(review["items"]) if review else []
        if with_b3:
            b3, b3_where = independent_categories(clip, version, fresh)
            cats |= b3
            where += b3_where
    return cats, fails, where


def hit(clip, version, group, cats, where):
    if group & cats:
        return "kategoria"
    span = LOCATIONS.get((clip, version, "".join(sorted(group))))
    if span and any(span[0] <= t <= span[1] for _, t in where):
        return "miejsce"
    return None


def main():
    only_edges = "--edges" in sys.argv
    with_b3 = "--b2" not in sys.argv
    fresh = "--fresh-b3" in sys.argv
    caught = missed = false_alarms = by_place = 0
    for clip, version, expected in POSITIVE:
        cats, fails, where = flagged(clip, version, only_edges, with_b3, fresh)
        for t in REQUIRED_CUTS.get((clip, version), []):
            if not any(f"{t:.2f} s" in f for f in fails):
                cats.discard("A"); cats.discard("B")
                print(f"   ✗ {clip}: cięcie {t:.2f} s nie oflagowane")
        groups = [g for g in expected if not only_edges or g & {"A", "B"}]
        hits = [hit(clip, version, g, cats, where) for g in groups]
        ok = all(hits)
        by_place += ok and "miejsce" in hits
        caught += ok
        missed += not ok
        print(f"{'✓' if ok else '✗'} {clip} {version}: oczekiwane {[sorted(g) for g in groups]}, zgłoszone {sorted(cats)}"
              + (f" — trafienie {hits}" if "miejsce" in hits else ""))
    for clip, version in NEGATIVE:
        cats, fails, _ = flagged(clip, version, only_edges, with_b3, fresh)
        known = ACCEPTED.get((clip, version), set())
        alarm = cats - known
        false_alarms += bool(alarm)
        note = f" (znane i zaakceptowane przez MK: {sorted(cats & known)})" if cats & known else ""
        print(f"{'✗ FAŁSZYWY ALARM' if alarm else '✓'} {clip} {version} (MK: ok): {sorted(alarm) or 'bez blokady'}{note}")
        for f in fails:
            print("     ", f)
    label = "B1" if only_edges else ("B1+B2+B3" if with_b3 else "B1+B2")
    print(f"\nwynik {label}: złapane {caught}/{len(POSITIVE)} (w tym {by_place} miejscem, inną kategorią), fałszywe alarmy {false_alarms}/{len(NEGATIVE)}")
    if SKIPPED:
        print(f"pominięte bramki (brak transkrypcji, wynik bez nich): {', '.join(f'{c} {v} {g}' for c, v, g in SKIPPED)}")
    sys.exit(0 if not missed and not false_alarms else 1)


if __name__ == "__main__":
    main()
