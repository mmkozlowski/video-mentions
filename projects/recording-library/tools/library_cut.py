#!/usr/bin/env python3
"""Wycięcie fragmentu z GOTOWEJ biblioteki klipu, w miejscu (14.12).

Po co: poprawka jednego słowa w rolce (przejęzyczenie „program, system”, podwójne „bardzo”, „eee”) bez cięcia
od nowa z surówki. Najpierw sprawdź cięcie ze słuchu (tools/splice_guard.py: snap_to_silence + transcribe
na sklejonym PCM), potem:

  python3 tools/library_cut.py ch-doram-6-kody-15-minut 9.65:10.43 --why "przejęzyczenie „program,”"

Robi kopię build/library/<id>.bak-cut-<znacznik czasu>, przecina master.mp4 (12 ms fade jak cut.py, bez drugiej
korekty koloru), przelicza words.json, splices.json, segments.json (zakresy źródła dla edge_check) i wpis w
data/external-clips.json, usuwa master-x*.mp4 (package.py odtworzy tempo). Oś = oś master.mp4 biblioteki.
"""
import argparse
import datetime
import json
import shutil
import subprocess

import cut
from sources import DATA, LIBRARY

EDGE = 0.05


def remap_ranges(ranges, keep):
    """Zakresy źródła (kolejne odcinki osi biblioteki) po zostawieniu tylko `keep` z osi biblioteki."""
    out, acc = [], 0.0
    for x, y in ranges:
        a0, a1 = acc, acc + (y - x)
        acc = a1
        for k0, k1 in keep:
            s, t = max(a0, k0), min(a1, k1)
            if t - s > 0.01:
                out.append([round(x + (s - a0), 3), round(x + (t - a0), 3)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("cuts", nargs="+", help="od:do na osi master.mp4 biblioteki (do wycięcia)")
    ap.add_argument("--why", required=True, help="powód (trafia do origin w external-clips)")
    a = ap.parse_args()
    cuts = sorted(tuple(float(v) for v in c.split(":")) for c in a.cuts)

    lib = LIBRARY / a.clip
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = LIBRARY / f"{a.clip}.bak-cut-{stamp}"
    shutil.copytree(lib, backup)

    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", str(backup / "master.mp4")]))
    keep, pos = [], 0.0
    for x, y in cuts:
        keep.append([pos, x])
        pos = y
    keep.append([pos, duration])
    keep = [k for k in keep if k[1] - k[0] > 0.01]

    graph = cut.splice_graph(keep, 0.0, None, 0.0).replace(f"[vc]{cut.COLOR_GRADE}", "[vc]null")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(backup / "master.mp4"), "-filter_complex", graph,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", str(lib / "master.mp4")], check=True)
    for sped in lib.glob("master-x*.mp4"):
        sped.unlink()

    # słowo, którego środek leży w wycięciu, wypada (Whisper rozciąga słowo przed pauzą: „program,” 9,26–10,32)
    spoken = [w for w in json.load(open(backup / "words.json"))
              if not any(x <= (w["start"] + w["end"]) / 2 <= y for x, y in cuts)]
    words = cut.words_in(spoken, keep)
    json.dump(words, open(lib / "words.json", "w"), ensure_ascii=False, indent=0)

    def shift(t):
        return t - sum(y - x for x, y in cuts if y <= t + 1e-6)

    old_joins = json.load(open(backup / "splices.json")) if (backup / "splices.json").exists() else []
    joins = {round(shift(j), 3) for j in old_joins if not any(x - EDGE <= j <= y + EDGE for x, y in cuts)}
    joins |= {round(shift(x), 3) for x, _ in cuts}
    json.dump(sorted(joins), open(lib / "splices.json", "w"))

    reg = DATA / "external-clips.json"
    entries = json.load(open(reg))
    entry = next((e for e in entries if e["id"] == a.clip), None)
    if entry and entry.get("ranges"):
        old_ranges = entry["ranges"]
        entry["ranges"] = remap_ranges(old_ranges, keep)
        entry.update(duration=round(sum(y - x for x, y in entry["ranges"]), 3), end=entry["ranges"][-1][1],
                     start=entry["ranges"][0][0], splices=len(joins))
        entry["origin"] = (entry.get("origin", "") + f" | {stamp[:8]} library_cut {cuts}: {a.why}").strip(" |")
        reg.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n")
        recipe_file = lib / "recipe.json"   # package.py porównuje recipe ↔ wpis; rozjazd = „master nieaktualny”
        if recipe_file.exists():
            recipe = json.load(open(recipe_file))
            recipe["ranges"] = entry["ranges"]
            json.dump(recipe, open(recipe_file, "w"))
        segments_file = lib / "segments.json"
        if segments_file.exists():
            segments = json.load(open(segments_file))
            if [[s["start"], s["end"]] for s in segments] == old_ranges:
                rebuilt = []
                for r in entry["ranges"]:
                    base = next(s for s in segments if s["start"] - 1e-3 <= r[0] and r[1] <= s["end"] + 1e-3)
                    seg = dict(base, start=r[0], end=r[1])
                    if abs(r[0] - base["start"]) > 1e-3:
                        seg.update(prev_word_end=None, verified_start=f"{stamp[:8]} library_cut: {a.why}")
                    if abs(r[1] - base["end"]) > 1e-3:
                        seg.update(next_word_start=None)
                    rebuilt.append(seg)
                json.dump(rebuilt, open(segments_file, "w"), ensure_ascii=False, indent=1)
            else:
                print("⚠ segments.json nie odpowiada zakresom wpisu — nie ruszam (B1 sprawdzi stare zakresy)")
    print(f"✓ {a.clip}: {duration:.2f} → {sum(y - x for x, y in keep):.2f} s, kopia {backup.name}")
    for x, y in cuts:
        i = next((k for k, w in enumerate(words) if w["start"] >= shift(x) - 0.01), len(words))
        print(f"   {x:.2f}–{y:.2f}: …{' '.join(w['word'] for w in words[max(0, i - 4):i])} | "
              f"{' '.join(w['word'] for w in words[i:i + 4])}…")


if __name__ == "__main__":
    main()
