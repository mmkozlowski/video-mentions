#!/usr/bin/env python3.13
"""Bramka M miniatury YouTube (M1, M2, M3, M5 z ~/.claude/agents/monti.md) — pomiar, nie oko.

  python3.13 tools/thumb_check.py <miniatura.jpg> <wycinek.png>

Zapisuje <miniatura>.check.json obok miniatury ({result: PASS|FAIL, metrics, failed[]}) i kończy kodem 0 (PASS),
1 (FAIL) albo 2 (zły plik / brak argumentów). Wariant bez PASS nie trafia do podglądu, tailnetu ani Studia.

Co mierzy:
  M1  oczy na 35–40% wysokości kadru; szerokość twarzy ≥ 18% szerokości kadru; postać ≥ 1/3 wysokości kadru
  M2  wycinek to RGBA z realnym alfa (≥ 5% przezroczystych i ≥ 5% kryjących pikseli)
  M3  nic uciętego: maska postaci nie dotyka lewej, prawej ani górnej krawędzi kadru (dół wolno)
  M5  wycinek nie jest powiększany: jego rozdzielczość ≥ wysokości postaci w kadrze (skala ≤ 1,05)
M4 (hasło, wielkość słowa, odznaki) i M6 (dane klientów, maile, pasek adresu) zostają do oka.

Położenie postaci w kadrze: twarz wykryta w miniaturze i w wycinku (OpenCV Haar, oczy z kaskady oczu) daje skalę
i przesunięcie, którymi maska alfa wycinka przechodzi na kadr. Szerokość twarzy to ramka Haara (policzek–policzek),
czyli mniej niż od ucha do ucha: próg 18% liczony na niej jest ostrzejszy niż w regule, nie łagodniejszy.
"""
import datetime
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TOOL_VERSION = 2
EYES_MIN, EYES_MAX = 35.0, 40.0
FACE_WIDTH_MIN = 18.0
FIGURE_HEIGHT_MIN = 100 / 3
ALPHA_SHARE_MIN = 5.0
UPSCALE_MAX = 1.05
EDGE_PX = 2
ALPHA_SOLID = 128
# Haar: środek oczu leży zwykle ~40% wysokości ramki twarzy od góry — gdy kaskada oczu nic nie znajdzie.
EYES_IN_FACE_BOX = 0.40


def haar_face(rgb):
    """Największa twarz na obrazie: (x, y, w, h, eyes_y, eyes_estimated) w pikselach albo None."""
    import cv2
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=6, minSize=(max(24, gray.shape[1] // 40),) * 2)
    if len(faces) == 0:
        return None
    x, y, w, h = (int(v) for v in max(faces, key=lambda f: f[2] * f[3]))
    upper = gray[y:y + h // 2 + h // 10, x:x + w]
    eyes = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml").detectMultiScale(
        upper, scaleFactor=1.1, minNeighbors=5, minSize=(max(8, w // 10),) * 2)
    if len(eyes) >= 1:
        best = sorted(eyes, key=lambda e: e[2] * e[3], reverse=True)[:2]
        return x, y, w, h, y + float(np.mean([ey + eh / 2 for _, ey, _, eh in best])), False
    return x, y, w, h, y + h * EYES_IN_FACE_BOX, True


def placed_mask(alpha, cut_face, thumb_face, thumb_size):
    """Maska alfa wycinka przeniesiona na kadr miniatury (skala z szerokości twarzy, przesunięcie z jej położenia).

    Zwraca (maska w kadrze: bool HxW, skala, ile kryjących pikseli wypada poza kadr z lewej / prawej / góry)."""
    W, H = thumb_size
    scale = thumb_face[2] / cut_face[2]
    dx = thumb_face[0] - cut_face[0] * scale
    dy = thumb_face[1] - cut_face[1] * scale
    solid = alpha >= ALPHA_SOLID
    ys, xs = np.nonzero(solid)
    # Każdy kryjący piksel wycinka (co n-ty przy dużych plikach) → współrzędne w kadrze.
    step = max(1, int(np.sqrt(len(xs) / 400_000)))
    tx = (xs[::step] * scale + dx).astype(int)
    ty = (ys[::step] * scale + dy).astype(int)
    outside = {"left": int((tx < 0).sum()), "right": int((tx >= W).sum()), "top": int((ty < 0).sum())}
    inside = (tx >= 0) & (tx < W) & (ty >= 0) & (ty < H)
    mask = np.zeros((H, W), dtype=bool)
    mask[ty[inside], tx[inside]] = True
    return mask, scale, outside


def measure(thumb_path, cut_path, detect_face=haar_face):
    """Pomiar bramki; detect_face(rgb) → (x, y, w, h, eyes_y, eyes_estimated) | None (testy podają własny)."""
    metrics, failed = {}, []
    with Image.open(thumb_path) as thumb_img:
        thumb = np.asarray(thumb_img.convert("RGB"))
    H, W = thumb.shape[:2]
    metrics["thumb_size"] = [W, H]

    with Image.open(cut_path) as cut_img:
        metrics["cut_mode"] = cut_img.mode
        metrics["cut_size"] = list(cut_img.size)
        rgba = np.asarray(cut_img) if cut_img.mode == "RGBA" else None
    if rgba is None:
        failed.append(f"M2: wycinek {metrics['cut_mode']}, nie RGBA — potrzebny gotowy PNG z kanałem alfa")
        return metrics, failed
    alpha = rgba[:, :, 3]
    transparent = float((alpha < 16).mean() * 100)
    solid_share = float((alpha >= ALPHA_SOLID).mean() * 100)
    metrics["cut_transparent_pct"] = round(transparent, 1)
    metrics["cut_solid_pct"] = round(solid_share, 1)
    if transparent < ALPHA_SHARE_MIN or solid_share < ALPHA_SHARE_MIN:
        failed.append(f"M2: alfa nie jest wycinkiem ({transparent:.1f}% przezroczystych, {solid_share:.1f}% kryjących)")
        return metrics, failed

    thumb_face = detect_face(thumb)
    if thumb_face is None:
        failed.append("M1: nie znaleziono twarzy na miniaturze")
        return metrics, failed
    x, y, w, h, eyes_y, estimated = thumb_face
    metrics["face_box"] = [x, y, w, h]
    metrics["eyes_pct"] = round(eyes_y / H * 100, 1)
    metrics["eyes_estimated"] = bool(estimated)
    metrics["face_width_pct"] = round(w / W * 100, 1)
    if not EYES_MIN <= metrics["eyes_pct"] <= EYES_MAX:
        failed.append(f"M1: oczy na {metrics['eyes_pct']}% wysokości (wymóg {EYES_MIN:.0f}–{EYES_MAX:.0f}%)")
    if metrics["face_width_pct"] < FACE_WIDTH_MIN:
        failed.append(f"M1: twarz {metrics['face_width_pct']}% szerokości kadru (wymóg ≥ {FACE_WIDTH_MIN:.0f}%)")

    cut_face = detect_face(rgba[:, :, :3])
    if cut_face is None:
        failed.append("M3/M5: nie znaleziono twarzy w wycinku — nie da się ustalić położenia postaci")
        return metrics, failed
    mask, scale, outside = placed_mask(alpha, cut_face, thumb_face, (W, H))
    metrics["cut_scale"] = round(scale, 3)
    rows = np.nonzero(mask.any(axis=1))[0]
    figure_px = int(rows[-1] - rows[0] + 1) if len(rows) else 0
    metrics["figure_height_pct"] = round(figure_px / H * 100, 1)
    metrics["figure_height_px"] = figure_px
    touching = {"left": bool(mask[:, :EDGE_PX].any()) or outside["left"] > 0,
                "right": bool(mask[:, -EDGE_PX:].any()) or outside["right"] > 0,
                "top": bool(mask[:EDGE_PX, :].any()) or outside["top"] > 0}
    metrics["cut_at_edge"] = [side for side, hit in touching.items() if hit]
    if metrics["cut_at_edge"]:
        sides = {"left": "lewej", "right": "prawej", "top": "górnej"}
        failed.append("M3: postać ucięta przy " + ", ".join(sides[s] for s in metrics["cut_at_edge"]) + " krawędzi kadru")
    if metrics["figure_height_pct"] < FIGURE_HEIGHT_MIN:
        failed.append(f"M1: postać {metrics['figure_height_pct']}% wysokości kadru (zakaz < 1/3)")
    if scale > UPSCALE_MAX:
        failed.append(f"M5: wycinek powiększony ×{scale:.2f} — jego rozdzielczość jest mniejsza niż postać w kadrze")
    return metrics, failed


def file_sha256(path):
    """Odcisk miniatury w raporcie: po git clone/pull czasy plików są przypadkowe, hash nie."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_path(thumb_path):
    return Path(thumb_path).with_suffix(".check.json")


def run(thumb_path, cut_path, detect_face=haar_face):
    metrics, failed = measure(thumb_path, cut_path, detect_face)
    report = {
        "result": "FAIL" if failed else "PASS",
        "metrics": metrics,
        "failed": failed,
        "thumb": Path(thumb_path).name,
        "image_sha256": file_sha256(thumb_path),
        "cut": str(cut_path),
        "manual": ["M4: hasło 3–8 słów, główne słowo 12–18% wysokości, odznaki badges.py",
                   "M6: brak danych klientów, maili, paska adresu, „DO SPRAWDZENIA”, kwot spoza filmu"],
        "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "tool_version": TOOL_VERSION,
    }
    target = check_path(thumb_path)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(target)
    return report


def main(argv):
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    thumb, cut = Path(argv[1]), Path(argv[2])
    for f in (thumb, cut):
        if not f.is_file():
            print(f"✗ brak pliku {f}", file=sys.stderr)
            return 2
    report = run(thumb, cut)
    m = report["metrics"]
    print(f"{report['result']} {thumb.name}: oczy {m.get('eyes_pct', '–')}% · twarz {m.get('face_width_pct', '–')}% · "
          f"postać {m.get('figure_height_pct', '–')}% · alfa {m.get('cut_transparent_pct', '–')}% · skala ×{m.get('cut_scale', '–')}")
    for reason in report["failed"]:
        print(f"  ✗ {reason}")
    print(f"→ {check_path(thumb)}")
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
