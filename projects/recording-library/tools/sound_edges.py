#!/usr/bin/env python3
"""Krawędzie klipu według DŹWIĘKU, nie znacznika Whispera (08.12.2026).

MK: „nie możemy tak urywać słów” — r2711-a2 „dost…”, r2711-j3 „robi…”/„rusza…”. Whisper turbo kończy słowo przed
cichą końcową głoską („ć”, „p”, „m”), więc koniec liczony jako znacznik + zapas ucinał końcówkę, a ograniczenie
„nie wchodź na następne słowo” robiło resztę, gdy mówca mówił dalej bez pauzy.

  snap_clip_edges(source, ranges) → (ranges, tail_pad)
    koniec: pierwszy trwały spadek obwiedni do ciszy (≥ 60 ms) w 0,7 s za końcem zakresu + do 0,45 s ciszy z nagrania;
            gdy ciszy nie ma (mówi dalej) — najgłębszy dołek, a brakującą ciszę dogrywa cut.py (`tail_pad`)
    start:  tylko gdy obecny start nie leży w ciszy — pierwsza cisza w 150 ms za nim, inaczej najgłębszy dołek w ±50 ms
            (cofanie się wciąga końcówkę
            poprzedniego słowa: sprawdzone na J2 „…minucie. Pokażę” i S4 „…agenta.”)

Ten sam algorytm w `~/Youtube Projects/27-11/_robocze/export_library_clips.py` (snap_edges) dla rolek 27.11 i odc. 14.
Bramka po cięciu: tools/edge_check.py.
"""
import array
import math
import subprocess

from sources import SOURCES

WIN = 0.01
QUIET_ABS, QUIET_REL = -45.0, 25.0
END_SEARCH, HOLD, KEEP_SILENCE, TARGET_TAIL = 0.7, 0.06, 0.45, 0.4


def envelope(source, a, b):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.0, a):.3f}", "-to", f"{b:.3f}",
                          "-i", str(SOURCES[source]), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    samples = array.array("h", raw)
    n = int(16000 * WIN)
    out = []
    for i in range(0, len(samples) - n + 1, n):
        seg = samples[i:i + n]
        out.append(20 * math.log10(math.sqrt(sum(x * x for x in seg) / n) / 32768 + 1e-9))
    return out, max(0.0, a)


def speech_level(source, ranges):
    levels = []
    for a, b in ranges:
        levels += envelope(source, a, b)[0]
    levels.sort()
    return levels[int(len(levels) * 0.75)] if levels else -20.0


def back_to_silence(source, end, quiet, next_start):
    """Koniec wszedł w następne słowo (Whisper zaczyna je za późno — ch-module-9 „płaci | płaci”): gdy następne słowo
    z transkryptu startuje ≤ 0,25 s za końcem, a w 0,35 s przed końcem jest cisza ≥ 60 ms — koniec wraca do niej."""
    if next_start is None or next_start - end > 0.25:
        return None
    env, t0 = envelope(source, end - 0.35, end)
    hold = int(HOLD / WIN)
    runs = [i for i in range(len(env) - hold + 1) if all(d < quiet for d in env[i:i + hold])]
    if not runs:
        return None
    last = runs[-1] + hold                                          # koniec ostatniej ciszy przed dźwiękiem
    first = last - hold
    while first > 0 and env[first - 1] < quiet:
        first -= 1
    silence = (last - first) * WIN
    keep = min(silence, KEEP_SILENCE)
    return round(t0 + first * WIN + keep, 3), (round(TARGET_TAIL - keep, 3) if keep < 0.3 else 0.0)


def snap_end(source, end, quiet, next_start=None):
    back = back_to_silence(source, end, quiet, next_start)
    if back:
        return back
    env, t0 = envelope(source, end - 0.05, end + END_SEARCH)
    hold = int(HOLD / WIN)
    found = next((i for i in range(len(env) - hold) if all(d < quiet for d in env[i:i + hold])), None)
    if found is None:   # mówi dalej bez pauzy: najgłębszy dołek w pierwszych 0,45 s, cała cisza dograna
        search = env[:int(0.45 / WIN)] or env
        i = min(range(len(search)), key=lambda k: search[k])
        return round(t0 + i * WIN, 3), TARGET_TAIL
    tail = 0
    while found + tail < len(env) and env[found + tail] < quiet and tail * WIN < KEEP_SILENCE:
        tail += 1
    silence = tail * WIN
    pad = round(TARGET_TAIL - silence, 3) if silence < 0.3 else 0.0
    return round(t0 + found * WIN + silence, 3), pad


def snap_start(source, start, quiet):
    env, t0 = envelope(source, start - 0.05, start + 0.15)
    if not env:
        return start
    at = min(len(env) - 2, int(round((start - t0) / WIN)))
    if all(d < quiet for d in env[at:at + 2]):
        return start
    # start w ogonie poprzedniego słowa (S4: „…agenta | Sprzedawca”) → pierwsza cisza w 150 ms za nim
    ahead = [i for i in range(at, len(env)) if env[i] < quiet]
    if ahead:
        return round(t0 + ahead[0] * WIN, 3)
    near = env[:at + 6]
    return round(t0 + min(range(len(near)), key=lambda k: near[k]) * WIN, 3)


def snap_clip_edges(source, ranges, keep_end=False, next_start=None):
    if not SOURCES[source].exists():   # surówka poza tą maszyną (np. sesja z 8.10 usunięta z Downloads) — zakresy bez zmian
        return [list(r) for r in ranges], 0.0
    quiet = max(QUIET_ABS, speech_level(source, ranges) - QUIET_REL)
    ranges = [list(r) for r in ranges]
    tail_pad = 0.0
    if not keep_end:
        ranges[-1][1], tail_pad = snap_end(source, ranges[-1][1], quiet, next_start)
    ranges[0][0] = snap_start(source, ranges[0][0], quiet)
    return ranges, tail_pad
