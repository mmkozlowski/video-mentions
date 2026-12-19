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
  4. KAŻDE cięcie względem NAGRANIA ŹRÓDŁOWEGO (segments.json z eksportu: plik, start, koniec, sąsiednie słowa),
     progi w source_cuts(): R1 koniec (słowo brzmi dalej), R1 start (słowo zaczęło się przed startem),
     R3 start od urywka (końcówka poprzedniego słowa, potem cisza). FAIL = kategoria A/B bazy qa/cut-errors.jsonl.
     08.12 wieczór: v2 r2711-a8 („przepyta…” w haku) i r2711-vc3 („wycie…”) przeszły punkty 1–3 — urwanie było na
     sklejce w środku rolki, a cięcie trafiło w cichy dołek wewnątrz słowa; master sam z siebie tego nie pokazuje.

Wynik dopisywany do data/edge-check.json. `package.py --render` woła check() przed oddaniem pliku: FAIL = plik
nie trafia do Studia (studio_publish.py też go odrzuca), dopóki krawędź nie zostanie poprawiona.

  python3 tools/edge_check.py r2711-a2 o14-b3     # master z build/library/<id>/
  python3 tools/edge_check.py --file x.mp4        # dowolny plik (np. gotowa rolka bez muzyki)
"""
import array
import json
import math
import re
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


def stream_duration(path):
    """Długość ścieżki dźwięku na osi czasu (ffprobe); None, gdy nie da się odczytać."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return None


def norm(word):
    return re.sub(r"[^\wąćęłńóśźż]", "", word.lower())


def transcribe(path, start, end, prompt=None):
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "slice.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0, start):.3f}", "-to", f"{end:.3f}",
                        "-i", str(path), "-ac", "1", "-ar", str(SR), str(wav)], check=True)
        subprocess.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                        "--output-format", "txt", "--output-dir", tmp] + (["--initial-prompt", prompt] if prompt else []),
                       capture_output=True)
        txt = Path(tmp) / "slice.txt"
        return " ".join(txt.read_text().split()) if txt.exists() else ""


def check(path, splices=(), label=None, with_text=True, full_words=None):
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
        # 19.12 (ep-ai-22): master z rough_cut ma w dźwięku przerwy znaczników czasu na sklejkach (~1 klatka
        # na segment), więc długość z próbek PCM jest krótsza od osi filmu o kilka sekund. Wycinek tekstu
        # liczony od końca osi, inaczej „ostatnie 2 s” trafiają w środek zdania („w 2027 roku” → „w 2000”).
        end = stream_duration(path) or duration
        head_text = transcribe(path, 0, min(2.0, end))
        tail_text = transcribe(path, max(0, end - 2.0), end)
        if tail_text and not tail_text.rstrip("”\"' ").endswith(SENTENCE_END):
            # 14.12 (ep-vacuactiv v8): Whisper na 2-s wycinku bywa bez kropki („…i do usłyszenia”), choć pełna
            # transkrypcja klipu ma ją na tym samym słowie, a koniec jest ciszą (pkt 1). Wtedy to ostrzeżenie, nie FAIL.
            full_last = (full_words or [{}])[-1].get("word", "").strip()
            same_word = full_last and norm(full_last) == norm(tail_text.split()[-1])
            if same_word and full_last.rstrip("”\"' ").endswith(SENTENCE_END) and tail <= quiet:
                warn.append(f"wycinek końca bez kropki („…{tail_text[-40:]}”), pełna transkrypcja: „{full_last}” — odsłuchaj")
            else:
                fail.append(f"ostatnie słowo nie kończy zdania: „…{tail_text[-60:]}”")
        if not tail_text:
            warn.append("brak mowy w ostatnich 2 s (sprawdź, czy to zamierzona cisza)")
    return {"label": label or path.stem, "file": str(path), "ok": not fail, "fail": fail, "warn": warn,
            "speech_db": round(speech, 1), "head_db": round(head, 1), "tail_db": round(tail, 1),
            "head": head_text, "tail": tail_text}


CUT_SILENCE_ABS, CUT_SILENCE_REL = -50.0, 35.0   # cisza w źródle: poniżej max(−50 dB, mowa − 35 dB) przez ≥ 80 ms
CUT_TAIL_MS = 130          # R1: dźwięk ≥ 130 ms za cięciem (przed ciszą) = słowo trwa dalej
CUT_LOUD_REL = 10.0        # R1: brak ciszy w 0,3 s i poziom w cięciu ≥ mowa − 10 dB = cięcie w brzmiącym słowie
START_NEIGHBOUR = 0.3      # start: dźwięk przed startem dopuszczalny, gdy to poprzednie słowo z transkryptu (≤ 0,3 s)
SCRAP_MS, SCRAP_REL, SCRAP_SILENCE_MS = (100, 200), 12.0, 150   # R3: urywek 100–200 ms, ≥ mowa − 12 dB, potem ≥ 150 ms ciszy


CONTIGUOUS = 0.2        # s — krótsza przerwa między ujęciami z jednego pliku to ciągłość, nie cięcie


def source_cuts(segments):
    """FAIL-e dla cięć w środku słowa, sprawdzane na nagraniu źródłowym (nie na masterze).

    Progi skalibrowane 08.12 na prawdziwych błędach z notatek MK (a7 ×2, a8, vc3, z8, p1, j2 — wszystkie łapane)
    i na rolkach zaakceptowanych przez MK (a2, k1, v1, i1 — zero blokad). Zmiana progu = ponowny test:
    python3 tools/qa_regression.py
    """
    fail = []
    win, hold = 0.01, 8

    def env(path, a, b):
        samples = pcm(path, max(0.0, a), b)
        n = int(SR * win)
        return [20 * math.log10(math.sqrt(sum(x * x for x in samples[i:i + n]) / n) / 32768 + 1e-9)
                for i in range(0, len(samples) - n + 1, n)]

    def tail_ms(levels, quiet):
        """ms dźwięku do pierwszej ciszy ≥ 80 ms; None = ciszy brak w oknie."""
        for i in range(len(levels) - hold + 1):
            if all(d < quiet for d in levels[i:i + hold]):
                return i * 10
        return None

    def joined(x, y):
        """09.12 (odcinek): koniec ujęcia = start następnego w tym samym pliku — to nie jest cięcie (podział na bloki)."""
        # wstawka/łącznik między nimi (after_insert) = widz słyszy przerwę → to cięcie, sprawdzamy obie krawędzie
        return x["file"] == y["file"] and 0 <= y["start"] - x["end"] < CONTIGUOUS and not y.get("after_insert")

    for k, seg in enumerate(segments):
        path, a, b = seg["file"], seg["start"], seg["end"]
        nxt = segments[k + 1] if k + 1 < len(segments) else None
        prv = segments[k - 1] if k else None
        body = env(path, a, min(b, a + 20))
        speech = sorted(body)[int(len(body) * 0.75)] if body else -20.0
        quiet = max(CUT_SILENCE_ABS, speech - CUT_SILENCE_REL)
        tag = f"cięcie {k + 1}/{len(segments)}"
        if not (k == len(segments) - 1 and seg.get("padded")) and not (nxt and joined(seg, nxt)):
            w = env(path, b - 0.05, b + 0.3)
            at, ms = w[5], tail_ms(w[5:], quiet)
            if (ms is not None and ms >= CUT_TAIL_MS) or (ms is None and at >= speech - CUT_LOUD_REL):
                fail.append(f"{tag} (źródło {b:.2f} s, A): słowo brzmi dalej za końcem zakresu "
                            f"({'bez ciszy' if ms is None else f'{ms} ms'}, {at:.0f} dB) — urwane słowo")
        if prv and joined(prv, seg):
            continue
        if a < 0.3:
            # 13.12: zakres od początku pliku (master biblioteki jako źródło) — przed nim nie ma dźwięku do sprawdzenia,
            # start rolki sprawdza i tak check() na masterze
            continue
        w = env(path, a - 0.3, a + 0.05)
        at, ms = w[-6], tail_ms(w[:-5][::-1], quiet)
        prev = seg.get("prev_word_end")
        if at >= speech - CUT_LOUD_REL and (ms is None or ms >= CUT_TAIL_MS) and not (prev is not None and a - prev <= START_NEIGHBOUR):
            fail.append(f"{tag} (źródło {a:.2f} s, B): dźwięk słowa przed startem zakresu ({at:.0f} dB) — start w środku słowa")
        head = env(path, a, a + 0.6)
        sound, peak = 0, -200.0
        for i in range(len(head) - hold + 1):
            if all(d < quiet for d in head[i:i + hold]):
                silence = hold
                while i + silence < len(head) and head[i + silence] < quiet:
                    silence += 1
                if (SCRAP_MS[0] <= sound * 10 <= SCRAP_MS[1] and peak >= speech - SCRAP_REL
                        and silence * 10 >= SCRAP_SILENCE_MS):
                    fail.append(f"{tag} (źródło {a:.2f} s, B): zakres zaczyna się urywkiem {sound * 10} ms dźwięku, "
                                f"potem {silence * 10} ms ciszy — końcówka poprzedniego słowa")
                break
            if head[i] >= quiet:
                sound, peak = sound + 1, max(peak, head[i])
    return fail


def verified_split(fails, segments):
    """09.12: krawędź potwierdzona testem sklejki (transkrypcja złączonego audio + obwiednia) ma w segmencie
    `verified_start` / `verified_end` z powodem → FAIL tej krawędzi schodzi do uwag z powodem. Tylko z dowodem."""
    keep, notes, marks = [], [], {}
    for seg in segments:
        if seg.get("verified_start"):
            marks[("B", round(seg["start"], 2))] = seg["verified_start"]
        if seg.get("verified_end"):
            marks[("A", round(seg["end"], 2))] = seg["verified_end"]
    for f in fails:
        m = re.search(r"źródło ([\d.]+) s, (A|B)\)", f)
        why = m and marks.get((m.group(2), round(float(m.group(1)), 2)))
        (notes if why else keep).append(f"{f} → zweryfikowane: {why}" if why else f)
    return keep, notes


THUMP_REL = 15.0         # dB nad tłem
THUMP_ZCR = 5            # przejść przez zero na 10 ms (≈ < 250 Hz) — bas bez głosek
THUMP_MS = (20, 300)


def thumps(path, start, end, words=None, edge=0.3):
    """Stuk w mikrofon/blat na krawędzi ujęcia (MK 09.12, ep-bom 2:15,87): w ±300 ms od startu i końca, w części, która
    wchodzi do montażu. Kryterium: ≥ 20 ms i ≤ 300 ms ramek 10 ms z ZCR < 5 i poziomem ≥ tło + 15 dB, poza słowami
    (words = [{start,end}] w czasie źródła — WYMAGANE w praktyce: bez nich początek samogłoski po ciszy też spełnia
    kryterium). Dodatkowo stuk musi wyrastać z ciszy (50–150 ms wcześniej ramka bliska tłu). Normalizacja
    głośności potrafi podbić taki stuk o kilkanaście dB, więc w źródle bywa cichy, a w gotowym pliku już nie."""
    out = []
    for a, b, side in ((start, min(end, start + edge), "start"), (max(start, end - edge), end, "koniec")):
        ctx = pcm(path, max(0.0, a - 1.0), b + 1.0)
        n = int(SR * 0.01)
        frames = [ctx[i:i + n] for i in range(0, len(ctx) - n + 1, n)]
        levels = [20 * math.log10(math.sqrt(sum(x * x for x in f) / n) / 32768 + 1e-9) for f in frames]
        zcr = [sum(1 for x, y in zip(f, f[1:]) if (x < 0) != (y < 0)) for f in frames]
        floor = sorted(levels)[len(levels) // 10]
        base = max(0.0, a - 1.0)
        run = []
        for i, (lv, z) in enumerate(zip(levels, zcr)):
            t = base + i * 0.01
            inside = a <= t < b
            spoken = any(w["start"] - 0.05 <= t <= w["end"] + 0.05 for w in (words or []))
            if inside and lv >= floor + THUMP_REL and z < THUMP_ZCR and not spoken:
                run.append((t, lv, z))
                continue
            if run:
                ms = len(run) * 10
                first = int(round((run[0][0] - base) / 0.01))
                before = levels[max(0, first - 15):max(0, first - 5)]
                # stuk wyrasta z ciszy (ep-bom 132,7: −71 dB, 100 ms przed szczytem); ogon samogłoski po słowie ma przed
                # sobą głośną mowę — w oknie 50–150 ms wcześniej nie ma ramki bliskiej tłu
                from_silence = bool(before) and min(before) < floor + 10
                if THUMP_MS[0] <= ms <= THUMP_MS[1] and from_silence:
                    out.append({"time": round(run[0][0], 2), "side": side, "ms": ms, "peak": round(max(r[1] for r in run), 1),
                                "floor": round(floor, 1), "zcr": max(r[2] for r in run)})
                run = []
    return out


def check_clip(clip_id, with_text=True):
    folder = LIBRARY / clip_id
    splices_file = folder / "splices.json"
    splices = json.load(open(splices_file)) if splices_file.exists() else []
    words_file = folder / "words.json"
    full_words = json.load(open(words_file)) if words_file.exists() else None
    result = check(folder / "master.mp4", splices, clip_id, with_text, full_words)
    segments_file = folder / "segments.json"
    if segments_file.exists():
        segments = json.load(open(segments_file))
        cuts, checked = verified_split(source_cuts(segments), segments)
        result["warn"] += checked
        # 09.12 (ep-bom 2:15): stuk w mikrofon/blat na krawędzi ujęcia, podbity normalizacją
        # tylko z czasami słów (seg["words"]) — bez nich początek samogłoski po ciszy wygląda jak stuk
        # (sprawdzone 09.12 na v1, a2, k1, i1: same fałszywe trafienia)
        for k, seg in enumerate(segments):
            if not seg.get("words"):
                continue
            for h in thumps(seg["file"], seg["start"], seg["end"], seg["words"]):
                if seg.get("verified_thump"):
                    result["warn"].append(f"stuk {h['time']:.2f} s → zweryfikowane: {seg['verified_thump']}")
                    continue
                cuts.append(f"cięcie {k + 1}/{len(segments)} (źródło {h['time']:.2f} s, A): stuk {h['ms']} ms "
                            f"({h['peak']:.0f} dB, tło {h['floor']:.0f} dB, {h['side']}) — przesuń krawędź za stuk")
        result["fail"] += cuts
        result["ok"] = not result["fail"]
    else:
        result["warn"].append("brak segments.json — cięcia w środku rolki niesprawdzone względem źródła (stary eksport)")
    return result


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
