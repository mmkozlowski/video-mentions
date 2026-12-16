#!/usr/bin/env python3
"""Wstawienie zdania z innego mastera biblioteki do mastera odcinka, gdy surówki nie ma na dysku (16.12, ep-8-wdrozen).

episode_recut.py umie tylko WYCINAĆ z mastera v1. Uwagi MK typu „brak początku wątku” (ep-8-wdrozen 3:17, 5:07, 3:36)
wymagają DOŁOŻENIA zdania z tego samego nagrania — a surówki sesji i doram.mov nie ma już na dysku. Zdanie bierzemy
z innego mastera biblioteki, który je ma (cięte tym samym cut.py, ta sama korekta koloru i kadr), w punkcie, który
w obu masterach jest TĄ SAMĄ sklejką źródła (identyczna krawędź z cut.py) — wtedy wstawka siada bez nowej krawędzi.

Wynik w build/library/<id>/: master.mp4 (kopia strumieni przez concat, bez ponownej korekty koloru), words.json
(słowa po punkcie przesunięte o długość wstawki + słowa wstawki z jej words.json — kotwice storyboardu zostają),
splices.json, insert.json (punkt, długość) oraz przesunięte czasy liczbowe: storyboard (events at/until, chapters)
i teaser w assemble_episode.py. Ochrona przed podwójnym przesunięciem: insert-stamp.json.

  python3 tools/master_insert.py ep-8-wdrozen --dry   # tylko plan
  python3 tools/master_insert.py ep-8-wdrozen
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from sources import DATA, LIBRARY

ROOT = Path(__file__).resolve().parent.parent

PLANS = {
    # MK 15.11 (3:36): „dalej jest ucięte i zaczyna się w tym miejscu drugi case, ale ucięty” (wcześniej 3:17, 5:07 —
    # brak początku wątku). Po łączniku i „Klient dostawał … zamówienia w Excelu.” od razu „I w tym przypadku do tego
    # klienta polegało to na tym, żeby AI się nauczyło tego wszystkiego” — nie wiadomo, czego „wszystkiego”. Wchodzi
    # zdanie z nagrania (doram.mov 62,05–73,45, to samo co w zajawce mebli z 26.11 po uwadze Agaty):
    # „Kontrahent, który zamawiał, potrafił tą samą rzecz nazwać na kilkanaście różnych sposobów. Potrafił raz napisać
    # po niemiecku, raz po angielsku.” Punkt 201,89 mastera v1 = sklejka 40,75|521,85 źródła; w masterze zajawki ta
    # sama para krawędzi to 7,35 i 18,25.
    "ep-8-wdrozen": dict(
        master_v1="master-v1.mp4", words_v1="words-v1.json", splices_v1="splices-v1.json",
        at=201.89, donor="ch-doram-5-70-94--zajawka", donor_from=7.35, donor_to=18.25,
        why="kontekst drugiego case'u: kontrahent nazywa tę samą rzecz na kilkanaście sposobów (MK 15.11, 3:36)",
    ),
}


def run(*cmd):
    subprocess.run(cmd, check=True)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout
    return float(out)


def digest(text):
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def main(clip_id):
    plan = PLANS[clip_id]
    folder = LIBRARY / clip_id
    donor = LIBRARY / plan["donor"]
    at, a, b = plan["at"], plan["donor_from"], plan["donor_to"]
    delta = round(b - a, 3)
    v1 = folder / plan["master_v1"]
    print(f"{clip_id}: wstawka {plan['donor']} {a}–{b} ({delta} s) w {at} s mastera v1 — {plan['why']}")
    if "--dry" in sys.argv:
        return
    # 1. master: jeden filtr trim/atrim + concat (dokładnie co do próbki; bez korekty koloru — mastery już ją mają)
    total = duration(v1)
    graph = (f"[0:v]trim={0}:{at},setpts=PTS-STARTPTS[v0];[0:a]atrim={0}:{at},asetpts=PTS-STARTPTS[a0];"
             f"[1:v]trim={a}:{b},setpts=PTS-STARTPTS[v1];[1:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a1];"
             f"[0:v]trim={at}:{total},setpts=PTS-STARTPTS[v2];[0:a]atrim={at}:{total},asetpts=PTS-STARTPTS[a2];"
             "[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
    tmp = folder / "master.tmp.mp4"
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(v1), "-i", str(donor / "master.mp4"), "-filter_complex", graph,
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "1", "-movflags", "+faststart", str(tmp))
    tmp.replace(folder / "master.mp4")
    real = round(duration(folder / "master.mp4") - total, 3)
    if abs(real - delta) > 0.05:
        print(f"  ⚠ master dłuższy o {real} s zamiast {delta} s — przesunięcia liczę od planu")
    shift = lambda t: round(t + delta, 3) if t >= at - 0.001 else t
    # 2. słowa i sklejki
    words = json.load(open(folder / plan["words_v1"]))
    donor_words = [dict(w, start=round(w["start"] - a + at, 3), end=round(w["end"] - a + at, 3))
                   for w in json.load(open(donor / "words.json")) if a - 0.02 <= w["start"] < b - 0.05]
    out_words = [w for w in words if w["start"] < at] + donor_words + \
                [dict(w, start=shift(w["start"]), end=shift(w["end"])) for w in words if w["start"] >= at]
    json.dump(out_words, open(folder / "words.json", "w"), ensure_ascii=False, indent=0)
    donor_splices = [round(s - a + at, 3) for s in json.load(open(donor / "splices.json")) if a < s < b]
    splices = sorted({*(shift(s) for s in json.load(open(folder / plan["splices_v1"]))), at, round(at + delta, 3),
                      *donor_splices})
    json.dump(splices, open(folder / "splices.json", "w"))
    json.dump(dict(plan, delta=delta), open(folder / "insert.json", "w"), ensure_ascii=False, indent=1)
    print(f"  master {duration(folder / 'master.mp4'):.2f} s, słów +{len(donor_words)}, sklejki +{len(donor_splices) + 1}")
    # długość klipu bierze package.py z wpisu biblioteki (clip_len) — bez nowego wpisu render ucina koniec o delta
    # (16.12: pierwszy render ep-8 miał 801,6 s zamiast 810). external-clips.json nadpisuje wpis o tym samym id.
    reg = DATA / "external-clips.json"
    entries = {x["id"]: x for x in json.load(open(reg))}
    # wpis bazowy z clips.json/compilations.json (nie z external — ponowne uruchomienie nie przesuwa części drugi raz)
    base = next(c for name in ("compilations.json", "clips.json") for c in json.load(open(DATA / name)) if c["id"] == clip_id)
    entry = {**base, "duration": round(duration(folder / "master.mp4"), 3), "splices": len(splices),
             "origin": "tools/master_insert.py (master v1 + zdanie z innego mastera biblioteki — surówki brak na dysku)",
             "inserted": [dict(at=at, donor=plan["donor"], donor_from=a, donor_to=b, delta=delta)]}
    if isinstance(base.get("parts"), list):
        entry["parts"] = [dict(x, start=shift(x["start"])) if x.get("start", 0) > at else x for x in base["parts"]]
    entries[clip_id] = entry
    reg.write_text(json.dumps([entries[k] for k in sorted(entries)], ensure_ascii=False, indent=1) + "\n")
    # 3. czasy liczbowe (raz na parę v1 → ten plan)
    stamp = folder / "insert-stamp.json"
    key = digest(json.dumps(dict(plan, delta=delta), sort_keys=True))
    if stamp.exists() and json.loads(stamp.read_text()) == key:
        print("  czasy liczbowe już przesunięte dla tej wstawki — pomijam")
        return
    board = ROOT / "packaging" / "storyboards" / f"{clip_id}.json"
    if board.exists():
        sb = json.loads(board.read_text())
        moved = 0
        for e in sb.get("events", []):
            for k in ("at", "until"):
                if isinstance(e.get(k), (int, float)) and e[k] >= at:
                    e[k] = shift(e[k])
                    moved += 1
        for ch in sb.get("chapters", []):
            if isinstance(ch[0], (int, float)) and ch[0] >= at:
                ch[0] = shift(ch[0])
                moved += 1
        board.write_text(json.dumps(sb, ensure_ascii=False, indent=1))
        print(f"  storyboard: przesunięte {moved} czasów")
    asm = ROOT / "tools" / "assemble_episode.py"
    s = asm.read_text()
    m = re.search(r'    "%s": \[\(\d.*?\)\],' % re.escape(clip_id), s, re.S)
    if m:
        blk = m.group(0)
        new = re.sub(r"\((\d+\.\d+), (\d+\.\d+)\)",
                     lambda x: f"({shift(float(x.group(1)))}, {shift(float(x.group(2)))})", blk)
        asm.write_text(s.replace(blk, new))
        print("  teaser:", re.findall(r"\((\d+\.\d+), (\d+\.\d+)\)", new))
    stamp.write_text(json.dumps(key))


if __name__ == "__main__":
    main(sys.argv[1])
