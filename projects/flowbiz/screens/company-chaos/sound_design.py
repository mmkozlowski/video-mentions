#!/usr/bin/env python3
"""Syntetyczne efekty dźwiękowe do scen HTML w rolce „klocki 2027” (bez bibliotek, bez AI).

Sceny HyperFrames renderują się bez dźwięku. Ten skrypt robi pod nie ścieżki WAV zsynchronizowane
z osią czasu sceny (czasy z timeline'ów GSAP w scene.html), deterministycznie (stałe ziarno).

Użycie:  python3 screens/company-chaos/sound_design.py <katalog_wyjściowy>
Wynik:   company-chaos.wav (7,0 s), app-modules.wav (4,9 s), offer-ready.wav (6,0 s)
"""
import math
import random
import struct
import sys
import wave
from pathlib import Path

RATE = 48000


class Track:
    def __init__(self, seconds):
        self.samples = [0.0] * int(seconds * RATE)

    def add(self, start, signal):
        offset = int(start * RATE)
        for i, value in enumerate(signal):
            j = offset + i
            if 0 <= j < len(self.samples):
                self.samples[j] += value

    def write(self, path, gain=0.9):
        peak = max(1e-9, max(abs(s) for s in self.samples))
        scale = gain / peak
        with wave.open(str(path), "wb") as out:
            out.setnchannels(2)
            out.setsampwidth(2)
            out.setframerate(RATE)
            frames = bytearray()
            for s in self.samples:
                v = int(max(-1.0, min(1.0, s * scale)) * 32767)
                frames += struct.pack("<hh", v, v)
            out.writeframes(bytes(frames))


rng = random.Random(2027)


def env(n, attack, decay_rate):
    a = max(1, int(attack * RATE))
    return [(i / a if i < a else math.exp(-(i - a) / RATE * decay_rate)) for i in range(n)]


def pop(f0=900, f1=380, length=0.09, amp=0.5):
    n = int(length * RATE)
    e = env(n, 0.002, 38)
    out, phase = [], 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        phase += 2 * math.pi * f / RATE
        out.append(math.sin(phase) * e[i] * amp)
    return out


def click(amp=0.35, length=0.02):
    n = int(length * RATE)
    prev, out = 0.0, []
    for i in range(n):
        x = rng.uniform(-1, 1)
        out.append((x - prev) * amp * math.exp(-i / RATE * 260))
        prev = x
    return out


def error_buzz(amp=0.4):
    out = []
    for beep in range(2):
        n = int(0.085 * RATE)
        for i in range(n):
            t = i / RATE
            sq = 1.0 if math.sin(2 * math.pi * 150 * t) > 0 else -1.0
            out.append((0.6 * sq + 0.4 * math.sin(2 * math.pi * 300 * t)) * amp * (1 - i / n) ** 0.3)
        out += [0.0] * int(0.04 * RATE)
    return out


def whoosh(length=0.5, amp=0.5, rising=True):
    n = int(length * RATE)
    out, lp = [], 0.0
    for i in range(n):
        p = i / n
        cutoff = (0.02 + 0.25 * p) if rising else (0.27 - 0.25 * p)
        lp += cutoff * (rng.uniform(-1, 1) - lp)
        shape = math.sin(math.pi * p) ** 1.5
        out.append(lp * shape * amp * 3)
    return out


def ring(length=1.1, amp=0.28):
    n = int(length * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        gate = 1.0 if (t % 0.5) < 0.38 else 0.0
        trem = 0.5 + 0.5 * math.sin(2 * math.pi * 20 * t)
        out.append((math.sin(2 * math.pi * 440 * t) + math.sin(2 * math.pi * 480 * t)) * 0.5 * gate * trem * amp)
    return out


def drone(length, f0=48, f1=72, amp=0.35):
    n = int(length * RATE)
    out, phase = [], 0.0
    for i in range(n):
        p = i / n
        f = f0 + (f1 - f0) * p
        phase += 2 * math.pi * f / RATE
        saw = sum(math.sin(phase * k) / k for k in range(1, 7))
        swell = (p ** 1.6) * 0.85 + 0.15
        out.append(saw * swell * amp * (0.8 + 0.2 * math.sin(2 * math.pi * (3 + 9 * p) * i / RATE)))
    return out


def impact(amp=0.9, length=1.2):
    n = int(length * RATE)
    out, phase, lp = [], 0.0, 0.0
    for i in range(n):
        t = i / RATE
        f = 30 + 60 * math.exp(-t * 9)
        phase += 2 * math.pi * f / RATE
        lp += 0.12 * (rng.uniform(-1, 1) - lp)
        out.append((math.sin(phase) * math.exp(-t * 3.2) + lp * 2.2 * math.exp(-t * 14)) * amp)
    return out


def chime(amp=0.35, length=1.6):
    n = int(length * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        e = min(1.0, t / 0.004) * math.exp(-t * 3.0)
        out.append((math.sin(2 * math.pi * 880 * t) + 0.6 * math.sin(2 * math.pi * 1320 * t) + 0.3 * math.sin(2 * math.pi * 1760 * t)) * e * amp)
    return out


def pad(length, freqs=(110, 164.81, 220, 329.63), amp=0.12):
    n = int(length * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        e = min(1.0, t / 0.6) * min(1.0, (length - t) / 0.5)
        out.append(sum(math.sin(2 * math.pi * f * t + k) for k, f in enumerate(freqs)) * e * amp / len(freqs))
    return out


def company_chaos():
    tr = Track(7.0)
    tr.add(0.0, drone(6.65))
    for i in range(6):  # narzędzia wpadają
        tr.add(0.2 + i * 0.09, pop(700 + i * 60, 300))
    tr.add(0.55, whoosh(0.9, 0.35))  # połączenia się rysują
    for i in range(15):
        tr.add(1.1 + i * 0.03, click(0.12))
    for i in range(4):  # błędy
        tr.add(1.55 + i * 0.32, error_buzz())
    tr.add(3.0, whoosh(0.55, 0.6, rising=False))  # infrastruktura odpływa
    for i in range(8):  # kopie arkuszy
        tr.add(3.2 + i * 0.075, pop(1100, 520, 0.06, 0.35))
    tr.add(3.85, pop(500, 180, 0.15, 0.6))
    for r in range(7):
        tr.add(4.0 + r * 0.07, click(0.25))
    tr.add(4.55, error_buzz(0.45))
    tr.add(4.95, pop(600, 250, 0.1, 0.45))
    tr.add(5.3, ring(1.3))
    tr.add(6.2, whoosh(0.45, 0.7))
    tr.add(6.62, impact())
    return tr


def app_modules():
    tr = Track(4.9)
    tr.add(0.0, pad(4.9))
    for at in (0.2, 2.4, 4.6):  # zmiana modułu
        tr.add(at - 0.15, whoosh(0.35, 0.3))
        tr.add(at, click(0.4))
        tr.add(at + 0.05, pop(1300, 900, 0.05, 0.25))
    return tr


def offer_ready():
    tr = Track(6.0)
    tr.add(0.0, pad(6.0, amp=0.1))
    for i in range(8):  # chaos wsiąka w okno
        tr.add(0.25 + i * 0.22, whoosh(0.4, 0.22))
        tr.add(0.8 + i * 0.22, pop(1000, 700, 0.05, 0.25))
    for k in range(18):  # stoper i cena się liczą
        tr.add(2.8 + k * 0.078, click(0.3, 0.012))
    tr.add(4.3, impact(0.55, 0.8))
    tr.add(4.8, chime())
    return tr


if __name__ == "__main__":
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out_dir.mkdir(parents=True, exist_ok=True)
    company_chaos().write(out_dir / "company-chaos.wav")
    app_modules().write(out_dir / "app-modules.wav", gain=0.7)
    offer_ready().write(out_dir / "offer-ready.wav", gain=0.8)
    print("ok", out_dir)
