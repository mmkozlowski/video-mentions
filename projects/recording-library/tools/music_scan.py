#!/usr/bin/env python3
"""Skan ścieżki gotowego filmu na utwory spoza allowlisty (Content ID, ADR 2026-12-18-muzyka-allowlista-content-id).

Allowlista w package.py pilnuje storyboardu, nie gotowego pliku. Ten skan sprawdza sam plik: każdy utwór wzorcowy
(np. usunięte pliki Pixabay wyciągnięte z historii gita) tnie na okna 3 s i szuka każdego okna w ścieżce filmu
korelacją krzyżową z wybieleniem widma (GCC-PHAT, mono 8 kHz). Wynik = wysokość piku w odchyleniach standardowych.
Kalibracja 18.12 na plikach z utworem Jonasa: 32–69; czyste pliki: ≤ 12,6. Zwykła korelacja nie wystarcza: jingiel
pod muzyką planszy dawał 0,26 przy szumie 0,14.

  git show 8364d87^:projects/recording-library/assets/music/jonasblakewood-technology-startup-533868.mp3 > /tmp/ref/j.mp3
  python3.13 tools/music_scan.py --ref /tmp/ref/*.mp3 -- final/samples/a__reels-F.mp4 final/samples/b__reels-F.mp4

Kod wyjścia 1, gdy któreś okno przekroczy --threshold (domyślnie 20).
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 8000
WINDOW = 3.0
HOP = 1.5


def decode(path, rate=RATE):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(rate),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def best_match(track, window):
    """Siła dopasowania okna `window` w `track` (GCC-PHAT: wysokość piku / odchylenie) i przesunięcie (próbki).

    Wybielenie widma sprawia, że dokładna kopia utworu daje ostry pik także pod głosem i inną muzyką
    (jingiel Jonasa pod planszą: 30–70), a obce nagranie zostaje na poziomie szumu (< 13)."""
    n, m = len(track), len(window)
    if m == 0 or n < m or not np.any(window):
        return 0.0, 0
    size = 1 << int(np.ceil(np.log2(n + m)))
    cross = np.fft.rfft(track, size) * np.conj(np.fft.rfft(window - window.mean(), size))
    corr = np.fft.irfft(cross / (np.abs(cross) + 1e-12), size)[:n]
    std = corr.std()
    if std < 1e-12:
        return 0.0, 0
    lag = int(np.argmax(corr))
    return float(corr[lag] / std), lag


def scan(track, reference, rate=RATE, window=WINDOW, hop=HOP):
    """Lista (sekunda utworu, sekunda filmu, korelacja) dla każdego okna utworu wzorcowego."""
    size, step = int(window * rate), int(hop * rate)
    hits = []
    for start in range(0, max(len(reference) - size, 0) + 1, step):
        score, lag = best_match(track, reference[start:start + size])
        hits.append((start / rate, lag / rate, score))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", nargs="+", required=True, help="utwory wzorcowe (zakazane)")
    ap.add_argument("--threshold", type=float, default=20.0)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    references = {Path(r).name: decode(r) for r in a.ref}
    found = False
    for path in a.files:
        track = decode(path)
        print(f"{Path(path).name} ({len(track) / RATE:.1f} s)")
        for name, reference in references.items():
            top = max(scan(track, reference), key=lambda h: h[2])
            flag = top[2] >= a.threshold
            found |= flag
            print(f"  {'✗' if flag else '✓'} {name}: max {top[2]:.1f} (utwór {top[0]:.1f} s → film {top[1]:.1f} s)")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
