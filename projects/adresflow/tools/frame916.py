#!/usr/bin/env python3
"""Przekładnia kadru: ujęcie poziome → pion 1080x1920 gotowy dla `story.py`.

Po co osobny krok, skoro `story.py` i tak skaluje ujęcia: `build_video()` robi
`scale=increase,crop` — czyli PRZYCINA do 9:16 po środku. Na pionowym materiale
z Higgsfielda to jest właściwe zachowanie, ale na poziomym zdjęciu wnętrza
zostawia ok. 31 % szerokości i wycina pół pokoju. A cały dowód w spotach
„przed/po" polega na tym, że widz widzi TEN SAM, PEŁNY kadr.

Dlatego morfy 16:9 przechodzą najpierw tędy i trafiają do `build/screens/`
jako zwykłe piony — `shot_path()` szuka tam obok `assets/shots/`, więc dalej
nic w `story.py` nie trzeba zmieniać.

Trzy układy:

    hero    pełny kadr poziomy ostro na rozmytym tle z niego samego, delikatny
            najazd; pasmo siedzi WYŻEJ niż środek, bo pod nim lądują napisy
    split   PRZED nad PO — pierwsza i ostatnia klatka morfa, obie nieruchome;
            to jest ta plansza, na której widz porównuje meble sztuka po sztuce
    grid    galeria kilku zdjęć wpadających do kadru

Użycie:
    python3 tools/frame916.py                # wszystko z PLAN
    python3 tools/frame916.py hs1 dzialka    # wybrane
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SHOTS = os.path.join(ROOT, "assets", "shots")
PHOTOS = os.path.join(ROOT, "assets", "photos")
OUT = os.path.join(ROOT, "build", "screens")
TMP = os.path.join(ROOT, "build", "cache")
for d in (OUT, TMP):
    os.makedirs(d, exist_ok=True)

sys.path.insert(0, HERE)
import brand  # noqa: E402  (font marki + paleta — te same, co na planszach)

W, H = 1080, 1920

# Pasmo ze zdjęciem siedzi środkiem na 0,41 wysokości, nie na 0,5.
# Napisy w `brand.py` startują od y=1330, a znak AI siedzi jeszcze niżej —
# przy wyśrodkowaniu pasmo wchodziłoby pod pierwszą linię napisu.
HERO_CY = 0.41

# Pasmo musi się zmieścić między dolną krawędzią chrome a górną krawędzią
# napisu. Dla źródła 16:9 (pasmo 608 px) to nie jest żadne ograniczenie, ale
# rzut 3D jest KWADRATEM: przy pełnej szerokości pasmo ma 1080 px i sięga do
# 1327 px, czyli 61 px pod pierwszą linię napisu. Wychodziło to na siedmiu
# spotach naraz i nie widać tego na stopklatce bez napisu.
BAND_TOP_MIN = 210
BAND_BOTTOM_MAX = 1250
PUSH = 1.07        # najazd na pasmie przez całą długość ujęcia
BLUR = 46          # rozmycie tła; niżej niż 40 i widać, co jest na tle
BG_DIM = -0.26     # przyciemnienie tła, żeby odciąć je od ostrego pasma

# Układ `split`: dwa pasma 16:9 jedno nad drugim + przerwa.
#
# Para pasm na PEŁNEJ szerokości ma 1242 px wysokości, a wolnego miejsca między
# dolną krawędzią chrome (ok. 190 px) a pierwszą linią napisu (1330 px) jest
# tylko 1110 px — dolne zdjęcie wchodziło pod napis. Dlatego pasma są węższe
# niż kadr: 920 px daje stos 1054 px i mieści się z zapasem po obu stronach.
SPLIT_W = 920
SPLIT_GAP = 20
SPLIT_CY = 0.381   # środek pary pasm

# Plan przekładu. `src` bez rozszerzenia = plik w assets/shots/raw-<src>.mp4.
PLAN = {
    "hs1":     {"src": "raw-hs1-morph.mp4",     "mode": "hero"},
    "hs2":     {"src": "raw-hs2-morph.mp4",     "mode": "hero"},
    "hs3":     {"src": "raw-hs3-morph.mp4",     "mode": "hero"},
    "hs4":     {"src": "raw-hs4-morph.mp4",     "mode": "hero"},
    "remont":  {"src": "raw-remont-morph.mp4",  "mode": "hero"},
    "dzialka": {"src": "raw-dzialka-morph.mp4", "mode": "hero"},
    # Rzut jest kwadratem, nie 16:9 — `hero` radzi sobie z każdym aspektem,
    # bo liczy wysokość pasma z proporcji źródła.
    "rzut":    {"src": "raw-rzut-morph.mp4",    "mode": "hero"},
    # Wznoszenie drona nad działką z obrysem — jedyne z nowych ujęć, w którym
    # RUSZA SIĘ KAMERA. Idzie na otwarcie spotu o działkach, bo zmierzone
    # otwarcia mówią, że ruch w pierwszej sekundzie waży więcej niż treść
    # (`.ai/memory/copy-i-hook.md`), a plansza porównawcza jest nieruchoma.
    "dron":    {"src": "raw-dron-wznos.mp4",    "mode": "hero"},

    # ── Materiał v2 (2026-09-05) ─────────────────────────────────────────
    # Nowe pary dostarczone przez właściciela: 4000x2252 zamiast 1600x900
    # i wyraźnie mocniejsza transformacja. Stare `hs1..hs4` zostają w PLAN,
    # bo zbudowano na nich spoty, które jeszcze mogą wrócić do porównania.
    "hs1-v2":     {"src": "raw-v2-hs1.mp4",     "mode": "hero"},
    "hs2-v2":     {"src": "raw-v2-hs2.mp4",     "mode": "hero"},
    "hs3-v2":     {"src": "raw-v2-hs3.mp4",     "mode": "hero"},
    "hs4-v2":     {"src": "raw-v2-hs4.mp4",     "mode": "hero"},
    "remont1-v2": {"src": "raw-v2-remont1.mp4", "mode": "hero"},
    "remont2-v2": {"src": "raw-v2-remont2.mp4", "mode": "hero"},

    # Łańcuch „wszystko znika → wszystko wraca". Trzy stany JEDNEGO kadru:
    # zagracone → puste → urządzone. Pusty pokój i home staging przyszły
    # z produkcji jako ten sam kadr, więc przejście jest prawdziwe, a nie
    # zestawione z dwóch różnych mieszkań.
    "znika1":  {"src": "raw-v2-znika1.mp4",  "mode": "hero"},
    "stawia1": {"src": "raw-v2-stawia1.mp4", "mode": "hero"},
    "znika2":  {"src": "raw-v2-znika2.mp4",  "mode": "hero"},
    "stawia2": {"src": "raw-v2-stawia2.mp4", "mode": "hero"},

    # Rendery 3D rzutów — PRAWDZIWY wynik produktu, orbita kamery wokół
    # modelu. Lepsze niż cokolwiek, co dało się wygenerować z pojedynczej
    # klatki, więc zastępują morf `rzut`.
    "rzut3d-1": {"src": "raw-rzut3d-render1.mp4", "mode": "hero"},
    "rzut3d-2": {"src": "raw-rzut3d-render2.mp4", "mode": "hero"},
    "rzut3d-3": {"src": "raw-rzut3d-render3.mp4", "mode": "hero"},

    # Odsłonięcia różdżką (`tools/wand.py`, 0 kredytów). Źródło leży w
    # build/wand/, nie w assets/shots/ — to materiał ODTWARZALNY z pary zdjęć.
    "wand-hs1":    {"src": "wand-hs1-wand.mp4",    "mode": "hero"},
    "wand-hs2":    {"src": "wand-hs2-wand.mp4",    "mode": "hero"},
    "wand-hs3":    {"src": "wand-hs3-wand.mp4",    "mode": "hero"},
    "wand-hs4":    {"src": "wand-hs4-wand.mp4",    "mode": "hero"},
    "wand-remont": {"src": "wand-remont-wand.mp4", "mode": "hero"},
    "wand-pusty":  {"src": "wand-pusty-wand.mp4",  "mode": "hero"},

    # Plansze porównawcze — z pierwszej i ostatniej klatki tego samego morfa.
    "hs1-v2-split": {"src": "raw-v2-hs1.mp4",       "mode": "split", "dur": 3.2},
    "hs2-v2-split": {"src": "raw-v2-hs2.mp4",       "mode": "split", "dur": 3.2},
    "pusty1-split": {"src": "raw-v2-znika1.mp4",    "mode": "split", "dur": 3.2,
                     "labels": ("Z MEBLAMI", "PUSTY POKÓJ")},
    "hs1-split":    {"src": "raw-hs1-morph.mp4",    "mode": "split", "dur": 3.2},
    "hs2-split":    {"src": "raw-hs2-morph.mp4",    "mode": "split", "dur": 3.2},
    "remont-split": {"src": "raw-remont-morph.mp4", "mode": "split", "dur": 3.2,
                     "labels": ("PUSTY POKÓJ", "PO ARANŻACJI")},
    "dzialka-split": {"src": "raw-dzialka-morph.mp4", "mode": "split", "dur": 3.2,
                      "labels": ("DZIAŁKA", "ZABUDOWA — WIZUALIZACJA")},

    # Dwie siatki, nie jedna mieszana. Pierwsza to materiał wejściowy, druga
    # wynik — razem grają beat „wgrywasz zdjęcia → dostajesz gotowe".
    #
    # UWAGA: to NIE są zdjęcia jednej nieruchomości. Mamy cztery pary z co
    # najmniej dwóch mieszkań, więc copy mówi „wgrywasz zdjęcia", a nie
    # „zdjęcia całego mieszkania" — brakujący pakiet 10 par z jednego lokalu
    # jest wypisany w README jako materiał do dosłania.
    # Siatki na materiale v2 (2026-09-05).
    "galeria-przed-v2": {"mode": "grid", "dur": 3.6, "cols": 2, "dir": "photos-v2",
                         "photos": ["HomeStaging 1a.jpg", "HomeStaging 2a.jpg",
                                    "HomeStaging 3a.jpg", "HomeStaging 4a.jpg"]},
    "galeria-po-v2":    {"mode": "grid", "dur": 3.6, "cols": 2, "dir": "photos-v2",
                         "photos": ["HomeStaging 1b.png", "HomeStaging 2b.png",
                                    "HomeStaging 3b.png", "HomeStaging 4b.jpg"]},
    "galeria-przed": {"mode": "grid", "dur": 3.6, "cols": 2,
                      "photos": ["przed1.webp", "przed2.webp",
                                 "przed3.webp", "przed-CZxYyuvD.webp"]},
    "galeria-po":    {"mode": "grid", "dur": 3.6, "cols": 2,
                      "photos": ["po1.webp", "po2.webp",
                                 "po3.webp", "po-CF8Pn4Vn.webp"]},
}


WAND = os.path.join(ROOT, "build", "wand")


def src_path(name):
    """Ujęcie źródłowe — z `assets/shots/` albo z `build/wand/`.

    Dwa katalogi, bo dwie różne rzeczy: `assets/` to materiał kupiony za
    kredyty albo dostarczony przez klienta, `build/wand/` to efekt liczony
    z pary zdjęć i odtwarzalny jednym poleceniem. Ścieżka względna typu
    `../wand/...` wyglądała na szybsze rozwiązanie, ale rozwija się względem
    `assets/`, więc trafia w nieistniejący katalog.
    """
    for base in (SHOTS, WAND):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return p
    raise SystemExit(f"Brak ujęcia '{name}' w assets/shots/ ani build/wand/")


def dur(p):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())


def size(p):
    """Wymiary obrazu. Odporne na pusty ogon po separatorze — przy części
    plików ffprobe zwraca „1600x900x", więc podział na „x" daje trzy pola
    i naiwne rozpakowanie wywala się dopiero na konkretnym materiale."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0:s=x", p],
        capture_output=True, text=True).stdout.strip()
    parts = [x for x in out.split("x") if x.strip()]
    if len(parts) < 2:
        raise SystemExit(f"ffprobe nie podał wymiarów dla {p} — plik uszkodzony "
                         f"albo nie jest wideo (zwrócił: {out!r})")
    return int(parts[0]), int(parts[1])


def run(args):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True)


def band_height(src_w, src_h, band_w=W):
    """Wysokość pasma po wpisaniu źródła w pełną szerokość kadru.

    Parzysta, bo libx264 nie przyjmuje nieparzystych wymiarów.
    """
    h = int(round(band_w * src_h / src_w))
    return h - (h % 2)


def hero_band(src):
    """Położenie i rozmiar pasma ze zdjęciem: (x, y, szerokość, wysokość).

    Wydzielone, bo z tej samej funkcji korzysta bramka `check.py` — inaczej
    kontrola liczyłaby geometrię po własnym wzorze i po pierwszej zmianie
    układu przestałaby pilnować tego, co faktycznie powstaje.
    """
    sw, sh = size(src)
    bw = W
    bh = band_height(sw, sh, bw)

    # Za wysokie pasmo ZWĘŻAMY, zamiast je przycinać — przycięcie zabrałoby
    # boki pokoju, czyli dokładnie ten dowód „ten sam kadr", o który chodzi.
    avail = BAND_BOTTOM_MAX - BAND_TOP_MIN
    if bh > avail:
        bh = avail - (avail % 2)
        bw = int(round(bh * sw / sh))
        bw -= bw % 2

    y = int(H * HERO_CY) - bh // 2
    y = max(BAND_TOP_MIN, min(y, BAND_BOTTOM_MAX - bh))
    return (W - bw) // 2, y, bw, bh


def split_band(src):
    """Dolna krawędź pary pasm w układzie `split`."""
    bh = band_height(*size(src), SPLIT_W)
    total = bh * 2 + SPLIT_GAP
    top = int(H * SPLIT_CY) - total // 2
    return top, total


def hero(key, cfg):
    src = src_path(cfg["src"])
    x, y, bw, bh = hero_band(src)
    d = dur(src)

    # Najazd liczony z numeru klatki (`on`), nie z zegara — dzięki temu ujęcie
    # jest deterministyczne i identyczne przy każdym przebiegu.
    zoom = (f"scale={int(bw * PUSH * 2)}:-2,"
            f"zoompan=z='min({PUSH},1+{PUSH - 1:.4f}*on/(30*{d:.3f}))':d=1:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={bw}x{bh}:fps=30")

    out = os.path.join(OUT, f"frame-{key}.mp4")
    run(["-i", src, "-filter_complex",
         f"[0:v]split[b][f];"
         f"[b]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
         f"gblur=sigma={BLUR},eq=brightness={BG_DIM}:saturation=1.18[bg];"
         f"[f]{zoom},setsar=1[fg];"
         f"[bg][fg]overlay={x}:{y},fps=30,setsar=1[v]",
         "-map", "[v]", "-an", "-r", "30", "-fps_mode", "cfr",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-pix_fmt", "yuv420p", out])
    return out


def _endpoints(src):
    """Pierwsza i ostatnia klatka morfa = zdjęcie PRZED i zdjęcie PO.

    Ostatniej klatki nie bierzemy z samego końca, tylko 0,12 s wcześniej —
    końcówka bywa najbardziej rozmyta przez kompresję międzyklatkową.
    """
    a = os.path.join(TMP, "sp-a.png")
    b = os.path.join(TMP, "sp-b.png")
    run(["-i", src, "-frames:v", "1", a])
    run(["-ss", f"{max(0.0, dur(src) - 0.12):.3f}", "-i", src, "-frames:v", "1", b])
    return a, b


def split(key, cfg):
    src = src_path(cfg["src"])
    sw, sh = size(src)
    bh = band_height(sw, sh, SPLIT_W)
    d = cfg.get("dur", 3.2)
    labels = cfg.get("labels", ("PRZED", "PO"))

    a, b = _endpoints(src)
    total_h = bh * 2 + SPLIT_GAP
    top = int(H * SPLIT_CY) - total_h // 2
    left = (W - SPLIT_W) // 2

    tag_a = brand.tag_layer(labels[0], SPLIT_W, bh)
    tag_b = brand.tag_layer(labels[1], SPLIT_W, bh)
    ta = os.path.join(TMP, f"{key}-tag-a.png")
    tb = os.path.join(TMP, f"{key}-tag-b.png")
    tag_a.save(ta)
    tag_b.save(tb)

    out = os.path.join(OUT, f"frame-{key}.mp4")
    run(["-loop", "1", "-t", f"{d:.3f}", "-i", a,
         "-loop", "1", "-t", f"{d:.3f}", "-i", b,
         "-loop", "1", "-t", f"{d:.3f}", "-i", ta,
         "-loop", "1", "-t", f"{d:.3f}", "-i", tb,
         "-filter_complex",
         # Tło: rozmyta wersja zdjęcia PO — daje kadrowi kolor sceny.
         f"[1:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
         f"gblur=sigma={BLUR},eq=brightness={BG_DIM}:saturation=1.18,fps=30[bg];"
         f"[0:v]scale={SPLIT_W}:{bh},fps=30[a];"
         f"[1:v]scale={SPLIT_W}:{bh},fps=30[b];"
         f"[bg][a]overlay={left}:{top}[s1];"
         f"[s1][b]overlay={left}:{top + bh + SPLIT_GAP}[s2];"
         f"[s2][2:v]overlay={left}:{top}[s3];"
         f"[s3][3:v]overlay={left}:{top + bh + SPLIT_GAP},setsar=1[v]",
         "-map", "[v]", "-an", "-r", "30", "-fps_mode", "cfr",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-pix_fmt", "yuv420p", out])
    return out


def grid(key, cfg):
    """Zdjęcia wpadają kolejno do siatki — dowód „cała nieruchomość", nie jedno ujęcie.

    Wejście stanowią zdjęcia, nie klipy, więc animacja jest w całości lokalna:
    każdy kafelek to osobny `overlay` z własnym oknem czasowym.
    """
    d = cfg.get("dur", 4.2)
    cols = cfg.get("cols", 2)
    base = os.path.join(ROOT, "assets", cfg.get("dir", "photos"))
    photos = [os.path.join(base, p) for p in cfg["photos"]]
    n = len(photos)
    rows = (n + cols - 1) // cols

    gap = 18
    cell_w = (W - gap * (cols + 1)) // cols
    cell_h = band_height(16, 9, cell_w)
    total_h = rows * cell_h + gap * (rows - 1)
    top = int(H * 0.44) - total_h // 2

    ins = []
    for p in photos:
        ins += ["-loop", "1", "-t", f"{d:.3f}", "-i", p]

    # Tło zbudowane z pierwszego zdjęcia, żeby kadr nie był płaską czernią.
    fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"gblur=sigma={BLUR},eq=brightness={BG_DIM - 0.06}:saturation=1.1,fps=30[bg]")
    prev = "bg"
    step = min(0.24, (d - 1.1) / max(1, n))
    for i in range(n):
        r, c = divmod(i, cols)
        x = gap + c * (cell_w + gap)
        y = top + r * (cell_h + gap)
        at = 0.22 + i * step
        fc += (f";[{i}:v]scale={cell_w}:{cell_h}:force_original_aspect_ratio=increase,"
               f"crop={cell_w}:{cell_h},fps=30[t{i}]")
        # `enable` zamiast animacji przezroczystości: kafelek albo jest, albo go
        # nie ma. Wpadanie po jednym w rytm i tak czyta się jak animacja, a nie
        # wymaga łańcucha `fade` na każdym wejściu.
        fc += (f";[{prev}][t{i}]overlay={x}:{y}:enable='gte(t,{at:.3f})'[s{i}]")
        prev = f"s{i}"
    fc += f";[{prev}]setsar=1[v]"

    out = os.path.join(OUT, f"frame-{key}.mp4")
    run(ins + ["-filter_complex", fc, "-map", "[v]", "-an",
               "-r", "30", "-fps_mode", "cfr",
               "-c:v", "libx264", "-crf", "18", "-preset", "medium",
               "-pix_fmt", "yuv420p", out])
    return out


MODES = {"hero": hero, "split": split, "grid": grid}


def main(keys):
    keys = keys or list(PLAN)
    for k in keys:
        if k not in PLAN:
            raise SystemExit(f"Nie znam ujęcia '{k}'. Dostępne: {', '.join(PLAN)}")
        cfg = PLAN[k]
        out = MODES[cfg["mode"]](k, cfg)
        print(f"   {k:16s} {cfg['mode']:6s} {dur(out):5.2f}s  {os.path.basename(out)}")


if __name__ == "__main__":
    main(sys.argv[1:])
