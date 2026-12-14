#!/usr/bin/env python3
"""Montaż roboczy odcinka z surowego nagrania: wybrane duble w kolejności z planu (EDL) → jeden plik MP4.

Zlecenie cmo 14.12 (odc. 22 i 23 z nagrań 13.12): „montaż roboczy, otwarte decyzje MK jako przełączniki, stan
domyślny = jak w nagraniu”. Plan leży w packaging/rough-cuts/<id>.json:

  {"source": "~/Youtube Projects/…/bez nazwy.mov",
   "ranges": [[od, do, "co"], …],                        # sekundy surówki, w kolejności odcinka
   "toggles": {"nazwa": {"decision": "…", "default": "jak w nagraniu",
                         "alt": {"drop": [[od, do]], "note": "…"}}}}

Krawędź każdego fragmentu dociąga się do najcichszego miejsca w ±SNAP s (RMS co 20 ms) — czasy segmentów Whispera
bywają przesunięte o kilkaset ms. Montaż roboczy NIE tnie wypełniaczy w środku fragmentów i nie dokłada plansz:
to materiał do decyzji, nie do publikacji (do Studia idzie dopiero odcinek po bramkach B1–B3).

  python3 tools/rough_cut.py packaging/rough-cuts/ai-22.json             # domyślnie: jak w nagraniu
  python3 tools/rough_cut.py packaging/rough-cuts/ai-22.json --alt dlugosc   # z wariantem przełącznika
  python3 tools/rough_cut.py packaging/rough-cuts/ai-22.json --dry
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

SNAP = 0.35
STEP = 0.02
FADE = 0.03
ROOT = Path(__file__).resolve().parent.parent


def pcm(source, start, end):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.0, start):.3f}", "-to", f"{end:.3f}",
                          "-i", str(source), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(float) / 32768


def quietest(source, t):
    """Najcichsze okno 20 ms w ±SNAP wokół t (sekunda surówki)."""
    a = max(0.0, t - SNAP)
    x = pcm(source, a, t + SNAP)
    hop = int(16000 * STEP)
    if len(x) < hop:
        return t
    db = [20 * np.log10(np.sqrt(np.mean(x[i:i + hop] ** 2)) + 1e-9) for i in range(0, len(x) - hop, hop)]
    # przy remisie bliżej zadanego punktu — nie odjeżdżamy w ciszę na pół sekundy bez potrzeby
    best = min(range(len(db)), key=lambda i: (round(db[i] / 3), abs(a + i * STEP - t)))
    return round(a + best * STEP + STEP / 2, 3)


def subtract(ranges, drops):
    out = []
    for a, b, why in ranges:
        parts = [(a, b)]
        for x, y in drops:
            parts = [p for c, d in parts for p in ((c, min(d, x)), (max(c, y), d)) if p[1] - p[0] > 0.3]
        out += [(c, d, why) for c, d in parts]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--alt", action="append", default=[], help="przełącznik w wariancie alternatywnym")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    plan_path = Path(a.plan)
    plan = json.loads(plan_path.read_text())
    source = Path(plan["source"]).expanduser()
    ranges = [tuple(r) for r in plan["ranges"]]
    for name in a.alt:
        alt = plan["toggles"][name]["alt"]
        ranges = subtract(ranges, alt.get("drop", []))
    snapped = [(quietest(source, x), quietest(source, y), why) for x, y, why in ranges]
    total = sum(y - x for x, y, _ in snapped)
    for x, y, why in snapped:
        print(f"  {int(x) // 60:02d}:{x % 60:05.2f}–{int(y) // 60:02d}:{y % 60:05.2f} ({y - x:5.1f} s)  {why}")
    print(f"{plan_path.stem}: {len(snapped)} fragmentów, {int(total) // 60}:{int(total) % 60:02d}"
          f"{' · przełączniki: ' + ', '.join(a.alt) if a.alt else ' · jak w nagraniu'}")
    if a.dry:
        return
    out_dir = ROOT / "build" / "rough-cuts"
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "".join(f"--{n}" for n in a.alt)
    out = out_dir / f"{plan_path.stem}--robocze{suffix}.mp4"
    graph, labels = "", ""
    for i, (x, y, _) in enumerate(snapped):
        d = y - x
        graph += (f"[0:v]trim={x:.3f}:{y:.3f},setpts=PTS-STARTPTS[v{i}];"
                  f"[0:a]atrim={x:.3f}:{y:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={FADE},"
                  f"afade=t=out:st={max(0.0, d - FADE):.3f}:d={FADE}[a{i}];")
        labels += f"[v{i}][a{i}]"
    graph += f"{labels}concat=n={len(snapped)}:v=1:a=1[v][a]"
    script = out_dir / f"{plan_path.stem}{suffix}.filter"
    script.write_text(graph)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source), "-filter_complex_script", str(script),
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    json.dump({"source": str(source), "toggles_alt": a.alt, "ranges": snapped},
              open(out.with_suffix(".edl.json"), "w"), ensure_ascii=False, indent=1)
    print("✓", out)


if __name__ == "__main__":
    main()
