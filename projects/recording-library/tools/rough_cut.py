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
  python3 tools/rough_cut.py packaging/rough-cuts/ai-22.json --master ep-ai-22   # master odcinka do biblioteki

`--master <id>` (19.12, AI 22/23 do ok. 20 min): ten sam plan jako master biblioteki build/library/<id>/ — master.mp4
(korekta koloru z cut.py), words.json z transkrypcji źródła (data/transcripts/<source>.json), splices.json, recipe.json,
mapa.json i wpis w data/external-clips.json. Dalej jak każdy odcinek: storyboard → package.py → assemble_episode.py.
Zakresy idą NIE po kolei (dogrywki z końca nagrania w środku odcinka), więc każdy kawałek koduje się osobno
(jeden graf trim/concat na 55-minutowym źródle buforowałby klatki między odległymi zakresami), a potem jedno
sklejenie bez ponownego kodowania obrazu. Opis zakresu zaczynający się od „!” = krawędzie bez przyciągania do ciszy.
`"beeps": [[od, do, "słowo"]]` w planie (czas źródła) = wypikanie: dźwięk zakresu zastępuje ton 1 kHz.
"""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import splice_guard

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
    """Krawędź w PRAWDZIWEJ ciszy w ±SNAP (splice_guard.snap_to_silence). 14.12: „najcichsze okno 20 ms” potrafiło
    wypaść w dołku między sylabami i uciąć głoskę (VacuActiv v14 „jest | źliwe”)."""
    return splice_guard.snap_to_silence(source, t, reach=SNAP)[0]


def subtract(ranges, drops):
    out = []
    for a, b, why in ranges:
        parts = [(a, b)]
        for x, y in drops:
            parts = [p for c, d in parts for p in ((c, min(d, x)), (max(c, y), d)) if p[1] - p[0] > 0.3]
        out += [(c, d, why) for c, d in parts]
    return out


BEEP_HZ = 1000
BEEP_DB = -16


def audio_filter(x, y, beeps):
    """Fade 12 ms na krawędziach (jak cut.splice_graph) + wypikanie słów, które wpadają w zakres [x, y)."""
    d = y - x
    chain = [f"afade=t=in:d=0.012", f"afade=t=out:st={max(0.0, d - 0.012):.3f}:d=0.012"]
    for b0, b1, *_ in beeps:
        s0, s1 = max(b0, x) - x, min(b1, y) - x
        if s1 > s0:
            chain.append(f"volume=enable='between(t,{s0:.3f},{s1:.3f})':volume=0")
    return ",".join(chain)



def source_segments(source, ranges, source_words, guard_ok):
    """Zakresy źródła w formacie edge_check (segments.json): plik, start, koniec, sąsiednie słowa, słowa zakresu.
    Krawędź z `guard_ok` (odsłuchana, z powodem, ±0,25 s) dostaje verified_start / verified_end."""
    accepted = [(float(t), why) for t, why in guard_ok]

    def reason(edge):
        return next((why for t, why in accepted if abs(t - edge) <= 0.25), None)

    segments = []
    for x, y in ranges:
        seg = {"file": str(source), "start": x, "end": y,
               "prev_word_end": max((w["end"] for w in source_words if w["end"] <= x + 0.01), default=None),
               "next_word_start": min((w["start"] for w in source_words if w["start"] >= y - 0.01), default=None),
               "words": [w for w in source_words if w["start"] >= x - 0.01 and w["end"] <= y + 0.01]}
        if reason(x):
            seg["verified_start"] = reason(x)
        if reason(y):
            seg["verified_end"] = reason(y)
        # „stuk” w powodzie = trafienie detektora stuków sprawdzone na źródle (np. dźwięczny nagłos, nie blat)
        thump = next((why for why in (reason(x), reason(y)) if why and "stuk" in why), None)
        if thump:
            seg["verified_thump"] = thump
        segments.append(seg)
    return segments

def frame_exact(ranges, fps=30, loudness=None):
    """Długość każdego zakresu do pełnych klatek: koniec na sąsiedniej granicy klatki (≤ 1 klatka).
    19.12 (ep-ai-22/23): obraz segmentu był dłuższy od dźwięku (całe klatki + klatka startu z surówki VFR);
    concat wstawiał w dźwięk przerwy do końca obrazu i oś mastera rosła o kilka sekund (+3,7 s na 78 zakresach),
    a words.json i plansze liczone z sumy zakresów rozjeżdżały się z mową.
    `loudness(t)` (dB źródła wokół t): z dwóch granic klatki wybierana cichsza — zaokrąglenie „do najbliższej”
    wjeżdżało o 10 ms w nagłos następnego słowa (B1 „słowo brzmi dalej”)."""
    out = []
    for x, y in ranges:
        frames = (y - x) * fps
        if abs(frames - round(frames)) < 1e-6:   # 1,40 × 30 = 42,0000000002 — to już pełne klatki
            frames = round(frames)
        ends = sorted({x + math.floor(frames) / fps, x + math.ceil(frames) / fps}, key=lambda e: abs(e - y))
        ends = [e for e in ends if e > x] or [x + 1 / fps]
        best = min(ends, key=loudness) if loudness and len(ends) > 1 else ends[0]
        out.append((x, round(best, 6)))
    return out


def loudness_at(source, t, half=0.01):
    """Poziom dB źródła w oknie ±half wokół t."""
    samples = pcm(source, t - half, t + half)
    return 20 * np.log10(np.sqrt(np.mean(samples ** 2)) + 1e-9) if len(samples) else -120.0


def master_drift(path, total, tolerance=0.1):
    """Długość osi (obraz i dźwięk z ffprobe), gdy odbiega od sumy zakresów o więcej niż `tolerance`; inaczej None."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.split()
    longest = max(float(x) for x in out if x not in ("", "N/A"))
    return longest if abs(longest - total) > tolerance else None


def build_master(clip_id, plan, ranges, described):
    import cut
    from sources import DATA, LIBRARY, SOURCES, load_words
    src_key = plan["source_key"]
    source = SOURCES[src_key]
    ranges = frame_exact(ranges, loudness=lambda t: loudness_at(source, t))
    beeps = plan.get("beeps", [])
    folder = LIBRARY / clip_id
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        listing = []
        for i, (x, y) in enumerate(ranges):
            part = tmp / f"p{i:03d}.mov"
            inputs = ["-ss", f"{x:.3f}", "-t", f"{y - x:.6f}", "-i", str(source)]
            afilter = audio_filter(x, y, beeps)
            frames = round((y - x) * 30)   # 19.12: surówka VFR — po -ss obraz startuje klatkę później i segment miał
            # o klatkę więcej niż dźwięk; setpts od zera + trim do liczby klatek = obraz i dźwięk tej samej długości
            graph = (f"[0:v]setpts=PTS-STARTPTS,{cut.COLOR_GRADE},fps=30,setsar=1,trim=end_frame={frames}[v];"
                     f"[0:a]{afilter}[a0]")
            hits = [(max(b0, x) - x, min(b1, y) - x) for b0, b1, *_ in beeps if min(b1, y) > max(b0, x)]
            if hits:   # ton pod wyciszonym słowem
                inputs += ["-f", "lavfi", "-t", f"{y - x:.6f}", "-i", f"sine=frequency={BEEP_HZ}:sample_rate=48000"]
                tone = "+".join(f"between(t,{s0:.3f},{s1:.3f})" for s0, s1 in hits)
                graph += (f";[1:a]volume={BEEP_DB}dB,volume=enable='not({tone})':volume=0,aformat=channel_layouts=mono[t];"
                          f"[a0]aformat=sample_rates=48000:channel_layouts=mono[am];[am][t]amix=inputs=2:normalize=0:duration=first[a]")
            else:
                graph += ";[a0]anull[a]"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", graph,
                            "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", str(part)], check=True)
            listing.append(f"file '{part}'")
            print(f"  ✂ {i + 1}/{len(ranges)}", end="\r", flush=True)
        (tmp / "list.txt").write_text("\n".join(listing) + "\n")
        tmp_out = folder / "master.tmp.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                        str(tmp_out)], check=True)
        total = sum(y - x for x, y in ranges)
        timeline = master_drift(tmp_out, total)
        if timeline is not None:
            raise SystemExit(f"✗ oś mastera {timeline:.2f} s ≠ suma zakresów {total:.2f} s — words.json i plansze "
                             "rozjechałyby się z mową; master nie podmieniony")
        tmp_out.replace(folder / "master.mp4")   # podmiana jednym ruchem (plik bywa podlinkowany w Studiu)
    words = cut.words_in(load_words(src_key), ranges)
    json.dump(words, open(folder / "words.json", "w"), ensure_ascii=False, indent=0)
    joins = [round(sum(y - x for x, y in ranges[:i]), 3) for i in range(1, len(ranges))]
    json.dump(joins, open(folder / "splices.json", "w"))
    # 19.12: zakresy źródła dla B1 (edge_check.source_cuts) — bez tego pliku cięcia w środku odcinka nie są
    # sprawdzane względem surówki. Krawędź z `guard_ok` planu (odsłuchana, z powodem) idzie jako verified_*.
    segments = source_segments(source, ranges, load_words(src_key), plan.get("guard_ok", []))
    json.dump(segments, open(folder / "segments.json", "w"), ensure_ascii=False, indent=1)
    recipe = {"source": src_key, "ranges": [list(r) for r in ranges], "beeps": beeps}
    json.dump(recipe, open(folder / "recipe.json", "w"))
    json.dump({"ranges": [list(r) for r in ranges], "why": [w for _, _, w in described]},
              open(folder / "mapa.json", "w"), ensure_ascii=False, indent=1)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "0.6", "-i", str(folder / "master.mp4"),
                    "-frames:v", "1", "-vf", "scale=640:-1", str(folder / "thumb.jpg")], check=True)
    reg = DATA / "external-clips.json"
    entries = {x["id"]: x for x in json.load(open(reg))}
    entries[clip_id] = {"id": clip_id, "kind": "episode", "source": src_key, "n": None, "code": None, "block": None,
                        "parent": None, "client": None, "title": plan.get("title", clip_id), "brand": "flowbiz",
                        "ranges": [list(r) for r in ranges], "duration": round(total, 3), "splices": len(joins),
                        "origin": "tools/rough_cut.py --master (surówka, plan packaging/rough-cuts)"}
    # 19.12: kolejność wpisów jak w pliku (nowy na końcu) — sortowanie przestawiało cały rejestr w diffie
    reg.write_text(json.dumps(list(entries.values()), ensure_ascii=False, indent=1) + "\n")
    print(f"✓ {folder / 'master.mp4'} ({int(total) // 60}:{int(total) % 60:02d}, sklejek {len(joins)})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--alt", action="append", default=[], help="przełącznik w wariancie alternatywnym")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--master", metavar="ID", help="master odcinka do build/library/<ID>/ zamiast podglądu roboczego")
    ap.add_argument("--check", action="store_true", help="sklejki przed renderem: krawędzie w ciszy + odsłuch połączeń")
    a = ap.parse_args()
    plan_path = Path(a.plan)
    plan = json.loads(plan_path.read_text())
    source = Path(plan["source"]).expanduser()
    ranges = [tuple(r) for r in plan["ranges"]]
    for name in a.alt:
        alt = plan["toggles"][name]["alt"]
        ranges = subtract(ranges, alt.get("drop", []))
    snapped = [(x, y, why) if why.startswith("!") else (quietest(source, x), quietest(source, y), why)
               for x, y, why in ranges]
    total = sum(y - x for x, y, _ in snapped)
    for x, y, why in snapped:
        print(f"  {int(x) // 60:02d}:{x % 60:05.2f}–{int(y) // 60:02d}:{y % 60:05.2f} ({y - x:5.1f} s)  {why}")
    print(f"{plan_path.stem}: {len(snapped)} fragmentów, {int(total) // 60}:{int(total) % 60:02d}"
          f"{' · przełączniki: ' + ', '.join(a.alt) if a.alt else ' · jak w nagraniu'}")
    if a.check:
        joins = splice_guard.joins_of([(x, y) for x, y, _ in snapped])
        problems = splice_guard.edges(source, joins)
        heard, fresh = splice_guard.listen(source, joins, ROOT / "build" / "rough-cuts" / f"{plan_path.stem}.guard.json")
        print(f"  odsłuch: {len(joins)} sklejek, nowych {fresh}")
        problems = splice_guard.accept(problems + heard, [tuple(x) for x in plan.get("guard_ok", [])])
        raise SystemExit(splice_guard.report(problems, plan_path.stem))
    if a.dry:
        return
    if a.master:
        build_master(a.master, plan, [(round(x, 3), round(y, 3)) for x, y, _ in snapped], snapped)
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
