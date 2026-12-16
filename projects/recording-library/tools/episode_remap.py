#!/usr/bin/env python3
"""Przeliczenie czasów liczbowych po przecięciu mastera (episode_recut): storyboard (at/until) i teaser
w assemble_episode.py. Stary czas → v1 (mapa poprzedniej rundy) → nowy czas (mapa.json).

Zabezpieczenie przed PODWÓJNYM przeliczeniem (14.12 r11: drugi remap po nieudanym przebiegu przesunął storyboard
o całą rundę): w build/library/<id>/remap-stamp.json zapisujemy parę (stara mapa, nowa mapa); ta sama para = pomijamy.

  python3 tools/episode_remap.py ep-vacuactiv build/library/ep-vacuactiv/mapa-prev.json
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from episode_recut import remap, unmap  # noqa: E402
from sources import LIBRARY  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def digest(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()[:12]


def main(clip_id, prev_map):
    folder = LIBRARY / clip_id
    pair = [digest(prev_map), digest(folder / "mapa.json")]
    stamp = folder / "remap-stamp.json"
    if pair[0] == pair[1]:
        print("remap: mapa bez zmian — nic do przeliczenia")
        return
    if stamp.exists() and json.loads(stamp.read_text()) == pair:
        print("remap: ta para map już przeliczona — pomijam (ochrona przed podwójnym przeliczeniem)")
        return
    old = json.load(open(prev_map))["ranges"]
    new = json.load(open(folder / "mapa.json"))["ranges"]

    def shift(t):
        v1 = unmap(t, old)
        x = remap(v1, new)
        if x is None:   # punkt w wyciętym kawałku → początek następnego zakresu
            acc = 0.0
            for a, b in new:
                if a > v1:
                    return round(acc, 3)
                acc += b - a
            return round(acc, 3)
        return x

    board = ROOT / "packaging" / "storyboards" / f"{clip_id}.json"
    if board.exists():
        b = json.loads(board.read_text())
        moved = 0
        for e in b.get("events", []):
            for k in ("at", "until"):
                if isinstance(e.get(k), (int, float)):
                    e[k] = shift(e[k])
                    moved += 1
        board.write_text(json.dumps(b, ensure_ascii=False, indent=1))
        print(f"remap: storyboard {moved} czasów")
    asm = ROOT / "tools" / "assemble_episode.py"
    s = asm.read_text()
    m = re.search(r'    "%s": \[\(\d.*?\)\],' % re.escape(clip_id), s, re.S)
    if m:
        blk = m.group(0)
        out = re.sub(r"\((\d+\.\d+), (\d+\.\d+)\)", lambda x: f"({shift(float(x.group(1)))}, {shift(float(x.group(2)))})", blk)
        asm.write_text(s.replace(blk, out))
        print("remap: teaser", re.findall(r"\((\d+\.\d+), (\d+\.\d+)\)", out))
    stamp.write_text(json.dumps(pair))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
