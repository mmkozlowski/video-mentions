#!/usr/bin/env python3
"""Nowy klip biblioteki wycięty z GOTOWEGO mastera innego klipu — gdy surówki nie ma już na dysku (14.12).

Po co: rolka organiczna z reklamy (MK 14.12: „Programista kontra ChatGPT”, „Zamówienie 11 stron”, „ERP kontra hala”
były tylko jako reklamy z CTA) = ten sam materiał bez końcowego wezwania do działania, czasem bez zająknięcia.
cut.py tnie z surówki (Downloads), której już nie ma — tu tniemy master biblioteki (16:9, kolor już nałożony,
więc BEZ drugiej korekty koloru) i zapisujemy klip tak, jakby powstał z surówki:

  build/library/<nowe id>/master.mp4   sklejka zakresów osi mastera (12 ms fade na sklejce, jak cut.py)
  words.json / splices.json            słowa i sklejki na osi nowego klipu (cut.words_in)
  recipe.json                          {"source", "ranges"} — ZAKRESY ŹRÓDŁA przeliczone z osi mastera, więc
                                       package.py (porównanie recipe ↔ clips) nie próbuje ciąć od nowa
  data/external-clips.json             wpis klipu (nadpisuje wpis o tym samym id — sources.load_clips)

  python3 tools/library_trim.py ad-33-g1 ad-33-g1--organiczna 0:13.10 13.52:26.95 --title "…"
Zakresy w sekundach osi mastera klipu bazowego (build/library/<baza>/words.json).
"""
import argparse
import json
import subprocess
from pathlib import Path

import cut
from sources import DATA, LIBRARY, load_clips


def to_source(base_ranges, t):
    """Sekunda osi mastera → sekunda źródła (master = sklejka zakresów źródła po kolei)."""
    acc = 0.0
    for a, b in base_ranges:
        if t <= acc + (b - a) + 1e-6:
            return round(a + (t - acc), 3)
        acc += b - a
    raise SystemExit(f"{t} poza masterem ({acc:.2f} s)")


def source_ranges(base_ranges, keep):
    """Zakres osi mastera może przechodzić przez sklejkę mastera — wtedy dzieli się na kawałki źródła."""
    out, acc, bounds = [], 0.0, []
    for a, b in base_ranges:
        bounds.append((acc, acc + (b - a), a))
        acc += b - a
    for x, y in keep:
        for m0, m1, s0 in bounds:
            lo, hi = max(x, m0), min(y, m1)
            if hi - lo > 1e-3:
                out.append([round(s0 + lo - m0, 3), round(s0 + hi - m0, 3)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("new_id")
    ap.add_argument("keep", nargs="+", help="od:do na osi mastera klipu bazowego")
    ap.add_argument("--title")
    ap.add_argument("--tail", type=float, default=0.0, help="dograna cisza na końcu (s), jak tail_pad w cut.py")
    a = ap.parse_args()
    keep = [tuple(float(v) for v in k.split(":")) for k in a.keep]
    base_dir = LIBRARY / a.base
    base_recipe = json.load(open(base_dir / "recipe.json"))
    base_words = json.load(open(base_dir / "words.json"))
    out = LIBRARY / a.new_id
    out.mkdir(parents=True, exist_ok=True)

    graph = cut.splice_graph([list(k) for k in keep], 0.0, None, a.tail).replace(f"[vc]{cut.COLOR_GRADE}", "[vc]null")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(base_dir / "master.mp4"), "-filter_complex", graph,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    str(out / "master.mp4")], check=True)
    words = cut.words_in(base_words, [list(k) for k in keep])
    json.dump(words, open(out / "words.json", "w"), ensure_ascii=False, indent=0)
    # sklejki: własne (między zakresami keep) + sklejki mastera bazowego, które leżą wewnątrz zachowanych zakresów —
    # package.py maskuje na nich skok obrazu zoomem, qa_review (G) je sprawdza
    base_joins = json.load(open(base_dir / "splices.json"))
    joins, acc = [], 0.0
    for i, (x, y) in enumerate(keep):
        if i:
            joins.append(round(acc, 3))
        joins += [round(acc + j - x, 3) for j in base_joins if x + 0.05 < j < y - 0.05]
        acc += y - x
    joins = sorted(set(joins))
    json.dump(joins, open(out / "splices.json", "w"))
    ranges = source_ranges(base_recipe["ranges"], keep)
    recipe = {"source": base_recipe["source"], "ranges": ranges, **({"tail_pad": a.tail} if a.tail else {})}
    json.dump(recipe, open(out / "recipe.json", "w"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.6", "-i", str(out / "master.mp4"), "-frames:v", "1",
                    "-vf", "scale=640:-1", str(out / "thumb.jpg")], check=True)

    base_clip = next(c for c in load_clips() if c["id"] == a.base)
    entry = {k: v for k, v in base_clip.items() if k not in ("ranges", "duration", "splices", "start", "end")}
    entry.update(id=a.new_id, ranges=ranges, duration=round(sum(y - x for x, y in keep) + a.tail, 3),
                 splices=len(joins), start=ranges[0][0], end=ranges[-1][1], parent=a.base,
                 origin=f"tools/library_trim.py z mastera {a.base} (surówki brak na dysku), oś mastera {keep}")
    if a.tail:
        entry["tail_pad"] = a.tail
    if a.title:
        entry["title"] = a.title
    reg = DATA / "external-clips.json"
    entries = {x["id"]: x for x in json.load(open(reg))}
    entries[a.new_id] = entry
    reg.write_text(json.dumps([entries[k] for k in sorted(entries)], ensure_ascii=False, indent=1) + "\n")
    print(f"✓ {a.new_id}: {entry['duration']:.2f} s, sklejek {entry['splices']}")
    print("  ", " ".join(w["word"] for w in words))


if __name__ == "__main__":
    main()
