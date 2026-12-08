#!/usr/bin/env python3
"""Zająknięcia i wypełniacze w gotowym klipie — kategoria D bazy błędów (qa/cut-errors.jsonl).

MK 08.12: „każde zająknięcie i wypełniacz ma być wycięty” — „yyy”, „eee”, „uu”, „y cy”, powtórzone sylaby,
zaczęte i porzucone słowa, zbitki liter. Whisper wygładza wypełniacze, więc:

  1. transkrypcja z czasem słów i `initial_prompt` z wypełniaczami („Yyy, eee, no, yyy…”) — model je zostawia;
  2. reguły na słowach: wypełniacz (y+, e+, u+, m+, „cy”), to samo słowo dwa razy z rzędu, słowo będące
     początkiem następnego („pozy- pozycjonowanie”), słowo 1–2-literowe spoza słownika spójników;
  3. energia: odcinek mowy ≥ 120 ms, którego nie pokrywa żadne słowo z transkryptu (niewyjaśniony dźwięk).

  python3 tools/filler_scan.py r2711-1 r2711-z8        # master z build/library/<id>/
  python3 tools/filler_scan.py --file final/samples/x.mp4
Wynik: lista trafień (czas, rodzaj, cytat); kod wyjścia 1, gdy coś znaleziono.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from edge_check import envelope, pcm, WIN
from sources import LIBRARY

PROMPT = "Yyy, eee, no więc, yyy, to jest, eee, tak. Mmm, uuu, y cy."
FILLER = re.compile(r"^(y+|ee+|uu+|mm+|mhm|yy+m*|eh+|ah+|hm+|cy)$")
SHORT_OK = {"a", "i", "o", "u", "w", "z", "y", "do", "na", "po", "od", "za", "ze", "we", "że", "to", "ta", "te",
            "co", "ja", "ty", "my", "wy", "on", "go", "mu", "mi", "ci", "się", "nie", "tak", "już", "jak", "bo", "ok", "ai",
            "it", "pl", "ii", "iv", "vi", "15", "50", "0", "ma", "tą", "tę", "tu", "of", "są", "da", "ją", "je", "by", "aż",
            "ku", "ze", "zł", "ok", "ii", "b", "c", "d", "e", "f", "x", "ten", "tej", "ich", "im", "ją", "no"}


def norm(word):
    return re.sub(r"[^\wąćęłńóśźż]", "", word.lower())


def words_of(path):
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-ac", "1", "-ar", "16000", str(wav)], check=True)
        subprocess.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                        "--word-timestamps", "True", "--initial-prompt", PROMPT, "--condition-on-previous-text", "False",
                        "--output-format", "json", "--output-dir", tmp], capture_output=True)
        out = Path(tmp) / "a.json"
        data = json.load(open(out)) if out.exists() else {"segments": []}
    return [w for s in data["segments"] for w in s.get("words", [])]


def scan(path):
    ws = words_of(path)
    hits = []
    for i, w in enumerate(ws):
        n = norm(w["word"])
        nxt = norm(ws[i + 1]["word"]) if i + 1 < len(ws) else ""
        if not n:
            continue
        if FILLER.match(n):
            hits.append((w["start"], "wypełniacz", w["word"].strip()))
        elif n == nxt and not re.search(r"[.?!,]$", w["word"].strip()) and n not in {"po", "i", "a", "nie", "tak", "bardzo"}:
            hits.append((w["start"], "powtórzone słowo", f"{w['word'].strip()} {ws[i + 1]['word'].strip()}"))
        elif (len(n) >= 2 and len(nxt) > len(n) + 1 and nxt.startswith(n) and n not in SHORT_OK
              and not re.search(r"[.?!]$", w["word"].strip())):
            hits.append((w["start"], "porzucony początek słowa", f"{w['word'].strip()} {ws[i + 1]['word'].strip()}"))
        elif len(n) <= 2 and n not in SHORT_OK and not n.isdigit():
            hits.append((w["start"], "zbitka / urywek", w["word"].strip()))
    env = envelope(pcm(path))
    speech = sorted(env)[int(len(env) * 0.75)] if env else -20.0
    for w in ws:
        dur, n = w["end"] - w["start"], norm(w["word"])
        if not (n and dur > 0.8 and dur > 0.35 + 0.09 * len(n)):
            continue
        # trop: Whisper skleja powtórzenie w jedno długie słowo. Potwierdzenie po energii: w środku słowa przerwa
        # (≥ 60 ms ciszy 30 dB pod mową), a po niej dźwięk wraca — pauza na końcu zdania tego nie ma
        seg = env[int(w["start"] / WIN):int(w["end"] / WIN)]
        quiet = speech - 30
        flags = [d < quiet for d in seg]
        runs, i = [], 0
        while i < len(flags):
            if flags[i]:
                j = i
                while j < len(flags) and flags[j]:
                    j += 1
                runs.append((i, j)); i = j
            else:
                i += 1
        inner = [(a, b) for a, b in runs if (b - a) * WIN >= 0.06 and a > 2 and any(not f for f in flags[b:b + 10])
                 and sum(not f for f in flags[b:]) * WIN >= 0.1]
        if inner:
            hits.append((w["start"], "zająknięcie w słowie (przerwa w środku)", f"{w['word'].strip()} {dur:.2f} s, "
                         f"przerwa {inner[0][0] * WIN + w['start']:.2f} s"))
    # niewyjaśniony dźwięk: mowa ≥ 120 ms poza słowami (luki między słowami > 0,25 s)
    loud = speech - 18
    gaps = [(ws[i]["end"], ws[i + 1]["start"]) for i in range(len(ws) - 1) if ws[i + 1]["start"] - ws[i]["end"] > 0.25]
    for a, b in gaps:
        seg = env[int((a + 0.06) / WIN):int((b - 0.06) / WIN)]
        run = best = 0
        for d in seg:
            run = run + 1 if d > loud else 0
            best = max(best, run)
        if best * WIN >= 0.12:
            hits.append((a, "dźwięk bez słowa", f"{best * WIN * 1000:.0f} ms mowy w luce {a:.2f}–{b:.2f} s"))
    return sorted(hits), ws


def main():
    args = sys.argv[1:]
    paths = [(Path(f).stem, Path(f)) for f in args[1:]] if args[:1] == ["--file"] else [(c, LIBRARY / c / "master.mp4") for c in args]
    found = 0
    for label, path in paths:
        hits, _ = scan(path)
        found += bool(hits)
        print(f"{'✗' if hits else '✓'} {label}: {len(hits)} trafień")
        for t, kind, quote in hits:
            print(f"   {t:6.2f} s  {kind}: {quote}")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
