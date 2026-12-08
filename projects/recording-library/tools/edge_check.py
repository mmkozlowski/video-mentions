#!/usr/bin/env python3
"""Kontrola krawędzi klipu: początek, koniec i sklejki mają leżeć na granicy słowa, w ciszy.

08.12.2026 (MK: „nie możemy tak urywać słów”): r2711-a2 kończył się na „dost…”, r2711-j3 na „robi…” i „rusza…”.
Przyczyna: koniec zakresu liczony ze znacznika Whispera (turbo kończy słowo przed cichą głoską „ć”, „p”),
nie z sygnału. Ta kontrola patrzy na DŹWIĘK, nie na znaczniki:

  1. obwiednia RMS (okna 20 ms): ostatnie 80 ms mastera muszą być ciszą
     (poniżej −45 dB albo 25 dB pod mową = 75. percentyl okien), pierwsze 20 ms — dołkiem (15 dB pod mową).
     Inaczej = urwane słowo → FAIL;
  2. transkrypcja pierwszych i ostatnich 2 s (mlx large-v3-turbo) — ostatnie słowo ma kończyć zdanie
     (. ? ! …). Inaczej → FAIL („nie kończy zdania”);
  3. sklejki (splices.json): poziom 15–55 ms po obu stronach cięcia; mowa głośniej niż 15 dB pod poziomem
     mowy po którejś stronie → OSTRZEŻENIE (do odsłuchu, nie blokuje — dołki wewnątrz słów bywają płytkie).

Wynik dopisywany do data/edge-check.json. `package.py --render` woła check() przed oddaniem pliku: FAIL = plik
nie trafia do Studia (studio_publish.py też go odrzuca), dopóki krawędź nie zostanie poprawiona.

  python3 tools/edge_check.py r2711-a2 o14-b3     # master z build/library/<id>/
  python3 tools/edge_check.py --file x.mp4        # dowolny plik (np. gotowa rolka bez muzyki)
"""
import array
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from sources import DATA, LIBRARY

SR = 16000
WIN = 0.02
EDGE = 0.08
SILENCE_ABS, SILENCE_REL = -45.0, 25.0
SPLICE_REL = 15.0
SENTENCE_END = (".", "?", "!", "…")
REPORT = DATA / "edge-check.json"


def pcm(path, start=None, end=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-to", f"{end:.3f}"]
    cmd += ["-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    return array.array("h", subprocess.run(cmd, capture_output=True, check=True).stdout)


def envelope(samples):
    n = int(SR * WIN)
    out = []
    for i in range(0, len(samples) - n + 1, n):
        seg = samples[i:i + n]
        out.append(20 * math.log10(math.sqrt(sum(x * x for x in seg) / n) / 32768 + 1e-9))
    return out


def transcribe(path, start, end):
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "slice.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0, start):.3f}", "-to", f"{end:.3f}",
                        "-i", str(path), "-ac", "1", "-ar", str(SR), str(wav)], check=True)
        subprocess.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                        "--output-format", "txt", "--output-dir", tmp], capture_output=True)
        txt = Path(tmp) / "slice.txt"
        return " ".join(txt.read_text().split()) if txt.exists() else ""


def check(path, splices=(), label=None, with_text=True):
    """→ {"ok": bool, "fail": [...], "warn": [...], "head": tekst, "tail": tekst}"""
    path = Path(path)
    env = envelope(pcm(path))
    duration = len(env) * WIN
    speech = sorted(env)[int(len(env) * 0.75)] if env else -20.0
    k =max(1, int(EDGE / WIN))
    fail, warn = [], []

    def level(windows):
        return 10 * math.log10(sum(10 ** (d / 10) for d in windows) / len(windows))

    # początek: rolka zaczyna się od razu od słowa (bez ciszy, hook), więc wystarczy, że cięcie leży w dołku
    # przed pierwszym słowem — pierwsze 20 ms co najmniej 15 dB pod mową; koniec wymaga prawdziwej ciszy
    head, tail = env[0] if env else -90.0, level(env[-k:])
    quiet = max(SILENCE_ABS, speech - SILENCE_REL)
    # przy mowie ciągłej (bez pauzy przed pierwszym słowem) start zalicza lokalny dołek: pierwsze 20 ms nie głośniej
    # niż najcichsze okno w 60 ms za nimi + 3 dB — inaczej cięcie leży w środku głoski
    local_min = min(env[1:4]) if len(env) > 3 else head
    if head > speech - SPLICE_REL and head > local_min + 3.0:
        fail.append(f"początek w środku dźwięku: {head:.1f} dB w pierwszych 20 ms (mowa {speech:.1f} dB, "
                    f"brak ciszy < {speech - SPLICE_REL:.1f} i dołka — najcichsze dalej {local_min:.1f})")
    if tail > quiet:
        fail.append(f"koniec w mowie (urwane słowo): {tail:.1f} dB w ostatnich {EDGE * 1000:.0f} ms (mowa {speech:.1f} dB, cisza < {quiet:.1f})")
    for t in splices:
        i = int(t / WIN)
        before, after = env[max(0, i - 3):max(1, i - 1)], env[i + 1:i + 3]
        for side, windows in (("przed", before), ("po", after)):
            if windows and level(windows) > speech - SPLICE_REL:
                warn.append(f"sklejka {t:.2f} s: mowa {side} cięciem ({level(windows):.1f} dB) — odsłuchaj")
    head_text = tail_text = ""
    if with_text:
        head_text = transcribe(path, 0, min(2.0, duration))
        tail_text = transcribe(path, max(0, duration - 2.0), duration)
        if tail_text and not tail_text.rstrip("”\"' ").endswith(SENTENCE_END):
            fail.append(f"ostatnie słowo nie kończy zdania: „…{tail_text[-60:]}”")
        if not tail_text:
            warn.append("brak mowy w ostatnich 2 s (sprawdź, czy to zamierzona cisza)")
    return {"label": label or path.stem, "file": str(path), "ok": not fail, "fail": fail, "warn": warn,
            "speech_db": round(speech, 1), "head_db": round(head, 1), "tail_db": round(tail, 1),
            "head": head_text, "tail": tail_text}


def check_clip(clip_id, with_text=True):
    folder = LIBRARY / clip_id
    splices_file = folder / "splices.json"
    splices = json.load(open(splices_file)) if splices_file.exists() else []
    return check(folder / "master.mp4", splices, clip_id, with_text)


def save(result):
    data = json.load(open(REPORT)) if REPORT.exists() else {}
    data[result["label"]] = result
    REPORT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def show(result):
    mark = "✓" if result["ok"] else "✗"
    print(f"{mark} {result['label']}: koniec {result['tail_db']} dB, mowa {result['speech_db']} dB"
          f" | początek: „{result['head'][:50]}” | koniec: „…{result['tail'][-50:]}”")
    for line in result["fail"]:
        print(f"   FAIL  {line}")
    for line in result["warn"]:
        print(f"   uwaga {line}")


def main():
    args = sys.argv[1:]
    failed = 0
    if args[:1] == ["--file"]:
        for f in args[1:]:
            r = check(f)
            show(r)
            failed += not r["ok"]
    else:
        for clip_id in args:
            r = check_clip(clip_id)
            save(r)
            show(r)
            failed += not r["ok"]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
