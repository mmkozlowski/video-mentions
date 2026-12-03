#!/usr/bin/env python3
"""Odsłonięcie „różdżką" — dotknięcie i zmiana rozchodząca się po zdjęciu.

Po co osobne narzędzie, skoro mamy morfy z modelu: morf pokazuje PROCES
(meble znikają), a to pokazuje SPRAWCZOŚĆ — ktoś dotyka zdjęcia i zmiana
rozchodzi się falą. To dwa różne przekazy i dwa różne spoty.

Praktyczna przewaga: efekt liczy się z DWÓCH zdjęć, więc kosztuje zero
kredytów i działa na każdej parze, także takiej, której nie opłaca się
morfować. Nowa para = jedna linijka w PLAN.

    python3 tools/wand.py                 # wszystko z PLAN
    python3 tools/wand.py hs1-wand        # jedna pozycja

Wynik jest POZIOMY, jak morfy — pion robi z niego `frame916.py`.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PAIRS = os.path.join(ROOT, "build", "morph-v2")
OUT = os.path.join(ROOT, "build", "wand")
os.makedirs(OUT, exist_ok=True)

W, H = 1600, 900
FPS = 30
DUR = 4.6          # tyle trwa całe ujęcie
HOLD = 0.55        # ile stoi na „przed", zanim dotknięcie zadziała
SWEEP = 2.30       # ile trwa przejście fali przez kadr
EDGE = 90          # miękkość krawędzi fali w pikselach
RING = 46          # grubość świecącej obwódki na czole fali
GLOW = 0.55        # jasność obwódki (0 = brak)


def build(key, cfg):
    a = os.path.join(PAIRS, cfg["a"] + ".jpg")
    b = os.path.join(PAIRS, cfg["b"] + ".jpg")
    for p in (a, b):
        if not os.path.exists(p):
            raise SystemExit(f"Brak {p} — najpierw znormalizuj parę do build/morph-v2/")

    # Punkt dotknięcia w ułamkach kadru, żeby dało się go opisać niezależnie
    # od rozdzielczości źródła.
    cx = int(W * cfg.get("x", 0.5))
    cy = int(H * cfg.get("y", 0.55))

    # Promień fali rośnie liniowo od HOLD do HOLD+SWEEP i dobiega do
    # najdalszego rogu, żeby na końcu nie został niezmieniony skrawek.
    far = max((cx ** 2 + cy ** 2) ** 0.5,
              ((W - cx) ** 2 + cy ** 2) ** 0.5,
              (cx ** 2 + (H - cy) ** 2) ** 0.5,
              ((W - cx) ** 2 + (H - cy) ** 2) ** 0.5)
    speed = far / SWEEP

    # `blend` liczy PIKSEL PO PIKSELU, więc cały efekt mieści się w jednym
    # wyrażeniu: odległość od punktu dotknięcia, próg zależny od czasu,
    # miękka krawędź i rozjaśnienie na czole fali.
    #
    # `A` to klatka „przed", `B` to „po". `f` jest udziałem obrazu „po":
    # 0 przed falą, 1 za nią, płynnie w pasie EDGE.
    d = f"hypot(X-{cx},Y-{cy})"
    r = f"max(0,(T-{HOLD}))*{speed:.3f}"
    f_expr = f"clip(({r}-{d})/{EDGE},0,1)"
    ring = f"exp(-pow(({d}-({r}))/{RING},2))*{GLOW}*if(gt(T,{HOLD}),1,0)"
    expr = f"clip((A*(1-({f_expr}))+B*({f_expr}))*(1+({ring})),0,255)"

    out = os.path.join(OUT, f"wand-{key}.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-t", f"{DUR}", "-r", f"{FPS}", "-i", a,
        "-loop", "1", "-t", f"{DUR}", "-r", f"{FPS}", "-i", b,
        "-filter_complex",
        f"[0:v]scale={W}:{H},setsar=1,format=gbrp[a];"
        f"[1:v]scale={W}:{H},setsar=1,format=gbrp[b];"
        f"[a][b]blend=all_expr='{expr}',format=yuv420p,fps={FPS}[v]",
        "-map", "[v]", "-an", "-t", f"{DUR}",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        out], check=True)
    return out


PLAN = {
    # Punkt dotknięcia dobrany tam, gdzie zmiana jest największa — fala ma
    # ruszyć z miejsca, na które widz i tak patrzy.
    "hs1-wand":    {"a": "hs1-a", "b": "hs1-b", "x": 0.42, "y": 0.62},
    "hs2-wand":    {"a": "hs2-a", "b": "hs2-b", "x": 0.46, "y": 0.58},
    "hs3-wand":    {"a": "hs3-a", "b": "hs3-b", "x": 0.50, "y": 0.60},
    "hs4-wand":    {"a": "hs4-a", "b": "hs4-b", "x": 0.55, "y": 0.62},
    "remont-wand": {"a": "wr1-a", "b": "wr1-b", "x": 0.50, "y": 0.55},
    "pusty-wand":  {"a": "hs1-a", "b": "pp1-b", "x": 0.42, "y": 0.62},
}


def main(keys):
    for k in keys or list(PLAN):
        if k not in PLAN:
            raise SystemExit(f"Nie znam pozycji '{k}'. Dostępne: {', '.join(PLAN)}")
        print(f"   {k:14} {os.path.basename(build(k, PLAN[k]))}")


if __name__ == "__main__":
    main(sys.argv[1:])
