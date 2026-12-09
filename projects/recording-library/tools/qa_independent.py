#!/usr/bin/env python3
"""B3 — niezależny przegląd gotowej rolki ŚWIEŻYM kontekstem → qa/<id>.review.json (MK 09.12).

Osobny przebieg modelu, który NIE widział montażu: nie dostaje planu cięć, notatek montażysty, wyników edge_check
ani qa_review (B1/B2). Dostaje tylko to, co dostałby Mateusz oglądający rolkę:
  - transkrypcję pliku końcowego z czasami (Whisper, word timestamps),
  - zapis „ze słuchu” z podpowiedzią wypełniaczy (yyy/eee nie są wygładzane),
  - przy każdym cięciu: zapis 2 s przed i 2 s po oraz dwie klatki (tuż przed i tuż po),
  - teksty plansz (do F i H),
  - checklistę A–H i przykłady prawdziwych błędów z qa/cut-errors.jsonl (few-shot).
Odpowiada jak MK: co brzmi urwanie, czego brakuje do zrozumienia, gdzie jest zająknięcie, który fakt może być
nieaktualny. Wątpliwość = ok (fałszywy alarm kosztuje Mateusza tyle samo, co przeoczenie).

  python3 tools/qa_independent.py <id> [--file final.mp4]
"""
import argparse
import datetime
import json
import re
import subprocess
import tempfile
from pathlib import Path

import edge_check
import filler_scan
import qa_review
from sources import LIBRARY, PROJECT

QA = PROJECT / "qa"
MODEL = "opus"          # inny model niż B2 (sonnet) — niezależne oko, nie drugi przebieg tego samego
CATEGORIES = dict(qa_review.CATEGORIES)


def example_lines(exclude):
    out = []
    for row in qa_review.load_examples(exclude=exclude):
        out.append(f"- [{row['category']}] {row.get('context', '')} → przyczyna: {row.get('cause', '')}")
    return "\n".join(out)


def stretched(word):
    """Ten sam próg co skaner długich słów (WYTYCZNE §2): Whisper chowa w takim słowie powtórkę albo „y cy”."""
    span = word["end"] - word["start"]
    return span > 0.8 and span > 0.35 + 0.09 * len(word["word"].strip(",.?!…"))


def frames(path, times, folder):
    shots = []
    for i, t in enumerate(times):
        pair = []
        for side, at in (("przed", t - 0.12), ("po", t + 0.12)):
            out = folder / f"cut{i + 1:02d}-{side}.jpg"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0, at):.3f}", "-i", str(path),
                            "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "5", str(out)], check=True)
            pair.append(str(out))
        shots.append(pair)
    return shots


def around_cuts(path, times):
    return [edge_check.transcribe(path, max(0.0, t - 2.0), t + 2.0, prompt=filler_scan.PROMPT) for t in times]


def prompt(clip, words, heard, cuts, cut_texts, shots, screens, examples):
    timed = " ".join(f"[{w['start']:.1f}–{w['end']:.1f}] {w['word']}" + (" ⟨rozciągnięte⟩" if stretched(w) else "")
                     for w in words)
    cut_block = "\n".join(f"Cięcie {i + 1} @ {t:.2f} s: „{txt}” — klatki: {a} | {b}"
                          for i, (t, txt, (a, b)) in enumerate(zip(cuts, cut_texts, shots))) or "(brak cięć w środku)"
    cats = "\n".join(f"  {k}: {v}" for k, v in CATEGORIES.items())
    return f"""Jesteś Mateuszem Kozłowskim. Oglądasz gotową rolkę 9:16 (~1 min) ze swoim nagraniem, zanim pójdzie do
publikacji. Nie wiesz, jak była montowana. Twoje wcześniejsze notatki do odrzuconych rolek (prawdziwe błędy):
{examples}

Rolka „{clip}”. Odczytaj narzędziem Read klatki wymienione przy cięciach (każda para: tuż przed i tuż po cięciu).

1) Transkrypcja z czasami (słowa; Whisper czasem wygładza zająknięcia i źle stawia końce słów):
{timed}

2) Zapis „ze słuchu” z podpowiedzią wypełniaczy (tu yyy/eee i powtórki są widoczne; Whisper z podpowiedzią potrafi
też dopisać „Yyy” na samym początku fragmentu — to nie jest dowód):
{heard}

3) Cięcia w środku rolki — co słychać 2 s przed i 2 s po każdym:
{cut_block}

4) Teksty plansz i podpisów na ekranie:
{chr(10).join('- ' + s for s in screens) or '(brak)'}

Checklista:
{cats}
Zasady oceny:
- A = słowo urwane albo zjedzone na początku/końcu rolki lub przy cięciu („przepyta”, „wycie…”, „asyst…”).
- B = rolka zaczyna się od końcówki poprzedniego zdania („…cie zaczyna się film”).
- C = słowo albo zdanie bez sensu w tym miejscu, przejęzyczenie, słowo wyrwane z kontekstu — także słowo-poprawka
  po przejęzyczeniu, które zostało samo (jedno słowo jako osobne zdanie albo doklejone po kropce, bez czasownika).
- D = zająknięcie, wypełniacz (yyy, eee, y cy), powtórzone słowo, falstart („darmo… darmowy”). Słowo oznaczone
  ⟨rozciągnięte⟩ w środku zdania to częsty ukryty błąd: zajrzyj do zapisu ze słuchu i do cięć obok; zła końcówka
  słowa (np. mianownik zamiast narzędnika) przy rozciągniętym słowie = D. Ostatnie słowo rolki przeciągnięte to NIE D.
- E = zdanie zaczęte i porzucone, przeskok, przez który nie wiadomo, o czym mowa.
- F = pojęcie, którego widz bez kontekstu nie zrozumie, a ani mowa, ani plansza go nie wyjaśnia — zwłaszcza termin
  branżowy w skróconym zdaniu („a drugi na X”), gdzie nie pada, czym X jest. Wyjaśnienie dopiero na planszy w innym
  momencie się nie liczy.
- G = widoczny przeskok obrazu przy cięciu (ta sama poza, głowa skacze) bez zmiany planu, zbliżenia ani planszy.
  G zapisujesz jako uwagę — nie blokuje (blokuje go osobna, deterministyczna kontrola).
- H = na planszy fakt, który szybko się zmienia (cena, licencja, płatna funkcja, limit) — oflaguj, jeśli wygląda na
  coś, co trzeba sprawdzić na dziś.
- Hook / cold open na początku: każde zdanie domknięte, hook to pytanie albo napięcie spłacane później; urwane zdanie w hooku = E (MK 09.12).
- Oflagowujesz tylko to, co faktycznie byś usłyszał/zobaczył i kazał poprawić. Wątpliwość = ok:true.

Odpowiedz WYŁĄCZNIE JSON-em:
{{"items": {{"A": {{"ok": true, "quote": "", "time": null, "note": ""}}, ... dla A–H}},
 "notatka_mk": "jedno-trzy zdania, jak notatka do montażysty; pusty string, jeśli rolka jest ok"}}
"""


def ask(text, folder):
    run = subprocess.run(["claude", "-p", "--model", MODEL, "--output-format", "json", "--allowedTools", "Read",
                          "--add-dir", str(folder)], input=text, capture_output=True, text=True, timeout=900)
    reply = json.loads(run.stdout).get("result", "") if run.stdout.strip().startswith("{") else run.stdout
    found = re.search(r"\{.*\}", reply or "", re.S)
    if not found:
        raise RuntimeError(f"B3: model nie zwrócił JSON-a: {(reply or run.stdout or run.stderr)[:600]}")
    data = json.loads(found.group(0))
    for key in CATEGORIES:
        data["items"].setdefault(key, {"ok": True, "quote": "", "time": None, "note": ""})
    # G z klatek 360 px to ocena na oko — uwaga dla montażysty, nie blokada; G blokuje B2 (visible_cuts, deterministycznie).
    # 09.12: jedyny alarm B3 na rolkach zatwierdzonych przez MK, którego nie dało się potwierdzić pomiarem (a2 11,4 s).
    g = data["items"]["G"]
    if not g["ok"]:
        data.setdefault("uwagi", []).append({"G": dict(g)})
        data["items"]["G"] = {"ok": True, "quote": "", "time": None, "note": "uwaga w „uwagi” (G blokuje B2)"}
    return data


def review(clip, path, words=None, cuts=None, screens=None):
    """words/cuts/screens podane z zewnątrz tylko w teście regresji (zamrożone v2); w normalnym trybie liczone tu."""
    path = Path(path)
    words = words if words is not None else qa_review.transcribe_words(path)
    if cuts is None:
        cuts = [round(t / qa_review.tempo(clip), 2) for t in json.load(open(LIBRARY / clip / "splices.json"))]
    screens = screens if screens is not None else sorted(set(qa_review.screen_texts(clip)))
    heard = qa_review.filler_text(path, words)
    with tempfile.TemporaryDirectory(prefix=f"b3-{clip}-") as tmp:
        folder = Path(tmp)
        # odcinek (09.12): ~100 cięć — klatki z równomiernej próbki 60 cięć, czasy wszystkich w tekście
        sample = cuts if len(cuts) <= 60 else [cuts[round(i * (len(cuts) - 1) / 59)] for i in range(60)]
        shots = frames(path, sample, folder)
        text = prompt(clip, words, heard, cuts, around_cuts(path, cuts), shots, screens, example_lines(clip))
        data = ask(text, folder)
    return {"id": clip, "file": str(path), "model": MODEL,
            "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "ok": all(i["ok"] for i in data["items"].values()), "items": data["items"],
            "notatka_mk": data.get("notatka_mk", ""), "uwagi": data.get("uwagi", [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--file")
    args = ap.parse_args()
    bad = 0
    for clip in args.clips:
        ep = qa_review.episode(clip)
        path = Path(args.file) if args.file else (Path(ep["file"]) if ep else qa_review.FINAL / f"{clip}__reels-F.mp4")
        result = review(clip, path)
        QA.mkdir(exist_ok=True)
        (QA / f"{clip}.review.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
        print(f"{'✓' if result['ok'] else '✗'} {clip} (B3, {MODEL})" + (f" — {result['notatka_mk']}" if result["notatka_mk"] else ""))
        for key, item in result["items"].items():
            if not item["ok"]:
                print(f"   {key} {CATEGORIES[key]}: {item.get('time')} s — {item.get('quote')} {item.get('note', '')}")
        bad += not result["ok"]
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
