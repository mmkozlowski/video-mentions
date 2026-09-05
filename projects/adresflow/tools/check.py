#!/usr/bin/env python3
"""Bramka jakości spotów — sprawdza to, czego nie widać na stopklatce.

Po co: każdy błąd zgłoszony przy odbiorze tej kampanii dało się zmierzyć, ale
żaden nie był widoczny w pojedynczej klatce. Lektor czytał „Agency" zamiast
„agencie" (słychać dopiero po odsłuchu), ekran wyceny leciał x15 (widać dopiero
w ruchu), rozmowa zaczynała się w środku (widać dopiero w kontekście), a napis
siadał na czacie (widać dopiero na tle konkretnego ujęcia). Oglądanie 25 spotów
po kolei nie jest metodą — te rzeczy trzeba liczyć.

    python3 tools/check.py                 # wszystkie spoty
    python3 tools/check.py meble czekanie   # wybrane
    python3 tools/check.py --quick          # bez Whispera (szybko, bez kontroli napisów)

Kod wyjścia 1, gdy cokolwiek jest BŁĘDEM. Ostrzeżenia nie blokują.

Czego ta bramka NIE robi: kontrola „napis kontra lektor" jest heurystyką na
rdzeniach słów, więc łapie GRUBY rozjazd (lektor mówi co innego niż plansza,
synteza czyta polskie słowo po angielsku), a nie drobną literówkę czy złą
odmianę. Wynik „✓" znaczy „nic nie odpadło od sensu", nie „copy jest poprawne".
"""
import json
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import brand    # noqa: E402
import story    # noqa: E402
import frame916  # noqa: E402
import finalize  # noqa: E402

CACHE = os.path.join(ROOT, "build", "cache", "whisper")
os.makedirs(CACHE, exist_ok=True)

# ── Progi ────────────────────────────────────────────────────────────────────
# Dolne 15 % kadru zasłania interfejs Reels i TikToka. Napis, którego nie widać,
# nie jest napisem — ta sama zasada, co przy znaku AI.
REELS_UI_TOP = 1632
# Chrome (eyebrow + znak marki) sięga ok. 190 px.
CHROME_BOTTOM = 200
# Ujęcie wykorzystane w mniejszym stopniu niż to jest materiałem wyrzuconym
# do kosza — zwykle znaczy, że fraza jest za krótka na to ujęcie.
MIN_SHOT_USE = 0.25
# Ile słów treściowych napisu musi paść w lektorze w tym samym oknie czasu.
MIN_WORD_OVERLAP = 0.60

# Ujęcia, na których napis jest ZAKAZANY — same są tekstem i widz je czyta.
NO_CAPTION_SHOTS = {"ekran-wa", "ekran-wa-notif"}

# Spoty, w których ścieżka NIE jest lektorem czytającym nasz tekst, tylko
# zdubbingowaną wypowiedzią postaci. Napisy są tam świadomą parafrazą w słowniku
# marki („rzut 3D" tam, gdzie dub mówi „trójwymiarowy plan"), więc rozjazd
# raportujemy jako uwagę, nie błąd.
PARAPHRASE_SPOTS = {"ugc"}


def norm(word):
    """Bez ogonków, bez interpunkcji, małymi literami."""
    w = unicodedata.normalize("NFKD", word.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", w)


# Whisper zapisuje część rzeczy fonetycznie i nie tam stawia granice słów:
# „captcha" wychodzi jako „kapcza", a „księga wieczysta" jako „księgawie
# czysta". Granice łata porównanie po sklejonym ciągu (niżej), ale zapis
# fonetyczny trzeba wymienić z nazwy.
ALIASES = [("kapcza", "captcha"), ("adres flow", "adresflow"), ("trzy de", "3d")]


def flat(text):
    """Cały tekst jako jeden ciąg bez spacji i ogonków.

    Porównujemy napis z lektorem po SKLEJONYM ciągu, a nie po zbiorze słów,
    bo Whisper regularnie myli granice wyrazów: „Home staging" zapisuje jako
    „Homestaging", a „księga wieczysta" jako „księgawie czysta". Przy zbiorze
    słów każdy taki przypadek to fałszywy alarm, a bramka, która krzyczy bez
    powodu, przestaje być czytana.
    """
    t = text.lower()
    for src, dst in ALIASES:
        t = t.replace(src, dst)
    return "".join(norm(w) for w in t.split())


# Polski odmienia wszystko, a napis jest kondensacją wypowiedzi, nie jej kopią:
# lektor mówi „widzi samą trawę", plansza pisze „Działka z trawą". Porównanie
# po pełnych formach zgłasza to jako rozjazd. Ucinamy więc do RDZENIA — cztery
# znaki wystarczą, żeby „trawą" i „trawę" oraz „zabudowa" i „zabudowy" spadły
# na wspólny prefiks, a jednocześnie za mało, żeby skleić dwa różne słowa.
STEM = 4


def content_words(text):
    """Rdzenie słów niosących treść — krótkie spójniki i przyimki nic nie wnoszą."""
    t = text.lower()
    for src, dst in ALIASES:
        t = t.replace(src, dst)
    return {n[:STEM] for n in (norm(w) for w in t.split()) if len(n) > 2}


def transcribe(vo_path, key):
    """Transkrypcja lektora z czasami, cache'owana w build/.

    Model `small`, nie `base`: `base` myli polskie końcówki i skróty, przez co
    zgłasza rozjazdy, których nie ma (czytał poprawne „CRM" jako „cykl").
    """
    out = os.path.join(CACHE, f"{key}.json")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(vo_path):
        subprocess.run(
            ["whisper", vo_path, "--model", "small", "--language", "pl",
             "--output_format", "json", "--output_dir", CACHE, "--fp16", "False"],
            capture_output=True, check=True)
        src = os.path.join(CACHE, os.path.basename(vo_path).rsplit(".", 1)[0] + ".json")
        if src != out:
            os.replace(src, out)
    with open(out, encoding="utf-8") as f:
        return json.load(f)["segments"]


def spoken_between(segments, start, end):
    """Wypowiedź z okna [start, end] jako jeden sklejony ciąg.

    Margines 0,35 s z obu stron: granice fraz z `silencedetect` i granice
    segmentów Whispera nie muszą się pokrywać co do klatki.
    """
    return "".join(flat(seg["text"]) for seg in segments
                   if seg["end"] > start - 0.35 and seg["start"] < end + 0.35)


def band_bottom(shot_name):
    """Dolna krawędź pasma ze zdjęciem — albo None, gdy ujęcie nie jest z frame916.

    Liczona z tych samych stałych, których używa `frame916.py`, żeby kontrola
    nie rozjechała się z generatorem po zmianie układu.
    """
    fname = story.SHOTS.get(shot_name, "")
    if not fname.startswith("frame-"):
        return None
    key = fname[len("frame-"):-len(".mp4")]
    cfg = frame916.PLAN.get(key)
    if not cfg:
        return None
    # `src_path` zna oba katalogi źródeł (assets/shots i build/wand); sklejanie
    # ścieżki ręcznie działało, dopóki wszystkie ujęcia leżały w jednym miejscu.
    src = frame916.src_path(cfg["src"]) if "src" in cfg else None
    if cfg["mode"] == "hero":
        _, y, _, bh = frame916.hero_band(src)
        return y + bh
    if cfg["mode"] == "split":
        top, total = frame916.split_band(src)
        return top + total
    return None


def caption_box(lines):
    """(góra, dół) bloku napisu w pikselach kadru."""
    size = brand.fit_size(lines)
    line_h = int(size * 1.30) + 18 + 16
    _, m0 = brand.line_layer(lines[0], size, False, 1330)
    top = 1330 - m0["h"] // 2
    _, mn = brand.line_layer(lines[-1], size, False, 1330 + (len(lines) - 1) * line_h)
    bottom = mn["cy"] + mn["h"] // 2
    return top, bottom


def groups_of(tl, total):
    """Grupy ujęć — dokładnie tak, jak liczy je `build_video()`."""
    groups, cur = [], None
    for seg in tl:
        if cur and cur["shot"] == seg["shot"]:
            cur["end"] = seg["end"]
        else:
            cur = {"shot": seg["shot"], "start": seg["start"], "end": seg["end"]}
            groups.append(cur)
    for i in range(len(groups) - 1):
        groups[i]["end"] = groups[i + 1]["start"]
    groups[0]["start"] = 0.0
    groups[-1]["end"] = total
    return groups


def probe(path):
    o = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,r_frame_rate:format=duration",
         "-of", "json", path], capture_output=True, text=True)
    if o.returncode:
        return None
    return json.loads(o.stdout)


def check_spot(key, quick=False):
    """Zwraca (lista błędów, lista ostrzeżeń, lista linii raportu)."""
    err, warn, log = [], [], []
    cfg = story.STORIES[key]
    vo = os.path.join(story.VOICE, f"vo-{key}.mp3")
    if not os.path.exists(vo):
        return [f"brak lektora {vo}"], [], []

    # ── plik wynikowy ────────────────────────────────────────────────────────
    dst = next((d for s, d, *_ in finalize.SPOTS
                if s == f"adresflow-{key}.mp4"), None)
    out = os.path.join(ROOT, "final", dst) if dst else None
    if not dst:
        warn.append("spot nie jest wpisany w SPOTS w finalize.py — nie trafi do final/")
    elif not os.path.exists(out):
        err.append(f"brak {dst} w final/ — uruchom finalize.py")
    else:
        info = probe(out)
        if info is None:
            err.append(f"{dst} nie daje się zdekodować")
        else:
            v = next(s for s in info["streams"] if s["codec_type"] == "video")
            has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
            fps = eval(v["r_frame_rate"])  # noqa: S307 — postać „30/1" z ffprobe
            bad = []
            if (v["width"], v["height"]) != (1080, 1920):
                bad.append(f'{v["width"]}x{v["height"]}')
            if abs(fps - 30) > 0.01:
                bad.append(f"{fps:.2f} fps")
            if not has_audio:
                bad.append("bez audio")
            if bad:
                err.append(f"{dst}: " + ", ".join(bad))
            log.append(f'   plik      {v["width"]}x{v["height"]} '
                       f'{fps:.0f}fps {float(info["format"]["duration"]):.1f}s')
        if dst not in finalize.AI_MAP:
            err.append(f"{dst}: brak wpisu w AI_MAP — rejestr oznaczeń AI byłby nieprawdziwy")

    # ── frazy ────────────────────────────────────────────────────────────────
    want = len(cfg["script"])
    bounds = story.detect_phrases(vo, want)
    if len(bounds) != want:
        err.append(f"frazy: scenariusz {want}, lektor {len(bounds)}")
        return err, warn, log
    log.append(f"   frazy     {want}")

    tl, total = story.build_timeline(vo, cfg["script"])

    # ── tempo ujęć ───────────────────────────────────────────────────────────
    fastest, cut, worst_use = 1.0, 0, 1.0
    for g in groups_of(tl, total):
        if g["shot"] == "end":
            continue
        span = g["end"] - g["start"]
        have = story.dur(story.shot_path(story.SHOTS[g["shot"]]))
        speed = have / span
        if speed > story.MAX_FAST:
            cut += 1
            use = (span * story.MAX_FAST) / have
            worst_use = min(worst_use, use)
            if use < MIN_SHOT_USE:
                warn.append(f'tempo: ujęcie „{g["shot"]}" pokazane w {use:.0%} '
                            f'({have:.1f}s materiału na slot {span:.1f}s)')
        else:
            fastest = max(fastest, speed)
        # Powyżej MAX_SLOW `build_video()` NIE zwalnia obrazu, tylko tnie ujęcie
        # na dwie części i drugą pokazuje w zbliżeniu. To zaprojektowane
        # zachowanie, więc nie jest błędem — ale powyżej dwukrotności widz
        # widzi to samo ujęcie dwa razy i warto o tym wiedzieć.
        stretch = span / have
        if stretch > 2.0:
            warn.append(f'tempo: ujęcie „{g["shot"]}" rozciągane x{stretch:.2f} '
                        f"— powtórzone z zoomem, bo materiału jest za mało")
    log.append(f"   tempo     maks x{fastest:.2f}, ciętych {cut}"
               + (f", najmniej wykorzystane {worst_use:.0%}" if cut else ""))

    # ── napisy: geometria ────────────────────────────────────────────────────
    for i, seg in enumerate(tl):
        if not seg["lines"]:
            continue
        if seg["shot"] in NO_CAPTION_SHOTS:
            err.append(f'napis nad ujęciem „{seg["shot"]}" (fraza {i}: '
                       f'„{" ".join(seg["lines"])}") — to ujęcie samo jest tekstem')
        top, bottom = caption_box(seg["lines"])
        if bottom > REELS_UI_TOP:
            err.append(f"napis {i} sięga {bottom} px — pod interfejsem Reels "
                       f"(próg {REELS_UI_TOP})")
        if top < CHROME_BOTTOM:
            err.append(f"napis {i} zaczyna się na {top} px — pod chrome")
        bb = band_bottom(seg["shot"])
        if bb is not None and bb > top:
            err.append(f'napis {i} („{seg["lines"][0]}") wchodzi na pasmo zdjęcia '
                       f'ujęcia „{seg["shot"]}": pasmo do {bb} px, napis od {top} px')
    log.append("   geometria sprawdzona")

    # ── napisy kontra lektor ─────────────────────────────────────────────────
    if quick:
        log.append("   napisy    pominięte (--quick)")
        return err, warn, log

    segments = transcribe(vo, key)
    checked = 0
    for i, run in enumerate(story.caption_runs(tl)):
        if not run["lines"]:
            continue
        cap = content_words(" ".join(run["lines"]))
        if not cap:
            continue
        said = spoken_between(segments, run["start"], run["end"])
        hit = sum(1 for w in cap if w in said) / len(cap)
        checked += 1
        if hit < MIN_WORD_OVERLAP:
            (warn if key in PARAPHRASE_SPOTS else err).append(f'napis „{" ".join(run["lines"])}" ({run["start"]:.1f}-'
                       f'{run["end"]:.1f}s) — lektor mówi co innego '
                       f"(pokrycie {hit:.0%}): „"
                       + " ".join(sorted(w for w in cap if w not in said))
                       + "\" nie pada")
    log.append(f"   napisy    {checked} plansz porównanych z lektorem")
    return err, warn, log


def main(keys, quick):
    keys = keys or [k for k in story.STORIES
                    if os.path.exists(os.path.join(story.VOICE, f"vo-{k}.mp3"))]
    n_err = n_warn = 0
    for k in keys:
        err, warn, log = check_spot(k, quick)
        mark = "✗" if err else ("!" if warn else "✓")
        print(f"\n{mark} {k}")
        for line in log:
            print(line)
        for e in err:
            print(f"   BŁĄD      {e}")
        for w in warn:
            print(f"   uwaga     {w}")
        n_err += len(err)
        n_warn += len(warn)
    print(f"\n── {len(keys)} spotów, {n_err} błędów, {n_warn} ostrzeżeń")
    return 1 if n_err else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args, "--quick" in sys.argv))
