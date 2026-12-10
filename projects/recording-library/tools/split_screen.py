"""Górna połowa rolki w układzie „ekran-góra / MK-dół” (MK 10.12): nagranie ekranu zsynchronizowane z mową klipu,
w ramce 1080×810, z przybliżeniem na klikany element i rozmyciem okien, których nie wolno pokazać.

Klip z biblioteki (build/library/<id>/segments.json: plik + zakres źródła każdego kawałka po cięciach) wskazuje,
który fragment kamery leci w danej chwili. Spec `packaging/split/<id>.json` mówi, jakie nagranie ekranu odpowiada
temu fragmentowi kamery:

    {"screens": [{"camera": "bom3.mov", "from": 665, "to": 1877, "file": "…/E2.mp4", "offset": 665},
                 {"camera": "bom3.mov", "from": 1751, "to": 1765, "file": "…/E2.mp4", "t0": 1185, "at": 1752.56}],
     "zooms":  [{"t": 742.0, "cx": 580, "cy": 260, "z": 2.2, "hold": 4.5}],   # czas kamery, piksele ekranu 1728×1080
     "blur":   [[1966.0, 2049.0]],                                          # czas kamery: rozmyty cały ekran
     "banner": {"file": "…/E2.mp4", "until": 62, "box": [528, 950, 636, 49]},   # baner nagrywarki do zakrycia
     "tempo": 1.05}

Czas ekranu = czas kamery − offset (albo t0 + (czas kamery − at) dla ekranu nienagrywanego pod tę mowę).
Kawałek kamery bez ekranu → tło palety (w storyboardzie i tak nie ma tam zdarzenia `split`).
Kadr nigdy nie wychodzi poza okno aplikacji APP_* (pasek adresu: ID rozszerzenia, adres IP serwera; tapeta).

Wynik: build/screens/<id>-split.mp4 (1080×810, 30 fps, czas kompozycji = czas klipu / tempo).
Użycie: python3 tools/split_screen.py <id>
"""
import json
import subprocess
import sys
from pathlib import Path

from sources import BUILD, LIBRARY, PROJECT

BOX_W, BOX_H = 1080, 810
SRC_W, SRC_H = 1728, 1080
WIN_W, WIN_H = 1440, 1080          # okno 4:3 przy Z = 1 (potem skala do ramki)
BASE_Z, BASE_CX, BASE_CY = 1.6, 870, 560   # 10.12 szkic 1: przy 1,25 tekst systemu w ramce był nieczytelny
# okno aplikacji w nagraniu 1728×1080: kadr nie wychodzi poza nie (tapeta, pasek adresu z ID rozszerzenia / IP serwera,
# baner nagrywarki pod oknem — szkic 1 pokazywał tapetę przy przybliżeniu na brzeg)
APP_L, APP_T, APP_R, APP_B = 105, 130, 1620, 1000
RAMP = 0.4
FPS = 30
BG = "0x0C1D18"


def zoom_exprs(zooms, seg_start):
    """Z(T), cx(T), cy(T) dla T = czas kamery = seg_start + t; wjazd/wyjazd smoothstep RAMP s."""
    T = f"(t+{seg_start:.3f})"
    zs, xs, ys = [], [], []
    for w in zooms:
        a, b = w["t"], w["t"] + w.get("hold", 3.0)
        lin = f"min(clip(({T}-{a:.3f})/{RAMP},0,1),clip(({b:.3f}-{T})/{RAMP},0,1))"
        k = f"({lin}*{lin}*(3-2*{lin}))"
        zs.append(f"{w['z'] - BASE_Z:.3f}*{k}")
        xs.append(f"{w['cx'] - BASE_CX:.1f}*{k}")
        ys.append(f"{w['cy'] - BASE_CY:.1f}*{k}")
    Z = f"({BASE_Z}" + "".join(f"+{z}" for z in zs) + ")"
    cx = f"({BASE_CX}" + "".join(f"+{x}" for x in xs) + ")"
    cy = f"({BASE_CY}" + "".join(f"+{y}" for y in ys) + ")"
    return Z, cx, cy


def screen_for(spec, camera, t):
    """(plik ekranu, czas ekranu) dla chwili t kamery; ostatnia pasująca reguła wygrywa (nadpisania na końcu listy)."""
    hit = None
    for s in spec["screens"]:
        if Path(camera).name == s["camera"] and s["from"] <= t < s["to"]:
            hit = s
    if not hit:
        return None, None
    st = hit["t0"] + (t - hit["at"]) if "t0" in hit else t - hit["offset"]
    return hit["file"], st


def piece(spec, seg, out, tempo, extra=0.0):
    s, e = seg["start"], seg["end"]
    d = e - s
    out_d = d / tempo + extra
    zooms = [z for z in spec.get("zooms", []) if z["t"] < e and z["t"] + z.get("hold", 3.0) > s]
    file, st = screen_for(spec, seg["file"], s)
    if not file:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={BG}:s={BOX_W}x{BOX_H}:r={FPS}",
                        "-t", f"{out_d:.3f}", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(out)], check=True)
        return
    Z, cx, cy = zoom_exprs(zooms, s)
    chain = f"fps={FPS},scale={SRC_W}:{SRC_H}:flags=lanczos,setsar=1"
    ban = spec.get("banner")
    if ban and Path(ban["file"]).name == Path(file).name and st < ban["until"]:
        x, y, w, h = ban["box"]
        chain += f",drawbox=x={x}:y={y}:w={w}:h={h}:color=white:t=fill:enable='lt(t+{st:.3f},{ban['until']})'"
    for a, b in spec.get("blur", []):
        if a < e and b > s:
            chain += f",gblur=sigma=28:enable='between(t+{s:.3f},{a:.3f},{b:.3f})'"
    chain += (f",scale=w='2*trunc({SRC_W / 2}*{Z})':h='2*trunc({SRC_H / 2}*{Z})':eval=frame:flags=lanczos,"
              f"crop={WIN_W}:{WIN_H}:x='clip({cx}*{Z}-{WIN_W / 2},{APP_L}*{Z},{APP_R}*{Z}-{WIN_W})'"
              f":y='clip({cy}*{Z}-{WIN_H / 2},{APP_T}*{Z},{APP_B}*{Z}-{WIN_H})',"
              f"scale={BOX_W}:{BOX_H}:flags=lanczos,setpts=(PTS-STARTPTS)/{tempo},"
              f"tpad=stop_mode=clone:stop_duration=2,format=yuv420p")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(st, 0):.3f}", "-t", f"{d:.3f}", "-i", file,
                    "-vf", chain, "-t", f"{out_d:.3f}", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
                    "-r", str(FPS), str(out)], check=True)


def build(clip_id):
    spec = json.load(open(PROJECT / "packaging" / "split" / f"{clip_id}.json"))
    tempo = spec.get("tempo", 1.05)
    segs = json.load(open(LIBRARY / clip_id / "segments.json"))
    tmp = BUILD / "screens" / f"_{clip_id}-split"
    tmp.mkdir(parents=True, exist_ok=True)
    parts = []
    for j, seg in enumerate(segs):
        parts.append(tmp / f"{j:02d}.mp4")
        piece(spec, seg, parts[-1], tempo, extra=0.4 if seg.get("padded") else 0.0)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = BUILD / "screens" / f"{clip_id}-split.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-movflags", "+faststart", str(out)], check=True)
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True).stdout)
    print(f"✓ {out.relative_to(PROJECT)} {dur:.2f} s ({len(segs)} kawałków, tempo {tempo})")


if __name__ == "__main__":
    for cid in sys.argv[1:]:
        build(cid)
