#!/usr/bin/env python3
"""Statyczne kreacje reklamowe — feed Meta, karuzele, LinkedIn.

Wideo i grafika statyczna sprzedają inaczej: w wideo dowodem jest RUCH
(transformacja dzieje się na oczach widza), w statyku — ZESTAWIENIE. Dlatego
te kreacje nie są klatkami ze spotów, tylko własnym układem: dwie kolumny,
lewa „tak było", prawa „po", i tyle wierszy, żeby widz zobaczył, że to nie
jedno szczęśliwe zdjęcie.

    python3 tools/posters.py             # wszystko do final/static/
    python3 tools/posters.py hs-pary     # jedna kreacja

Kreacje z przekształconymi zdjęciami niosą ten sam znak AI co spoty — art. 50
ust. 4 AI Act nie robi wyjątku dla grafiki. Rejestr: `final/static/README.md`.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PHOTOS = os.path.join(ROOT, "assets", "photos")
SCREENS = os.path.join(ROOT, "build", "screens")
OUT = os.path.join(ROOT, "final", "static")
TMP = os.path.join(ROOT, "build", "cache")
sys.path.insert(0, HERE)
import brand  # noqa: E402

os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

# Jasne tło, nie firmowa czerń. W feedzie kreacja konkuruje z ciemnymi zdjęciami
# wnętrz — biel je odcina i daje zdjęciom całą uwagę. Marka wchodzi znakiem
# i akcentem, nie tłem.
PAPER = (255, 255, 255)
INK = (17, 24, 39)
MUTED = (107, 114, 128)
RULE = (229, 231, 235)
# Firmowy fiolet (#8b5cf6) na jasnej pigułce daje ok. 3:1 — za mało na tekst.
# Ciemniejszy odcień tej samej rodziny trzyma markę i przechodzi kontrast.
ACCENT_INK = (91, 33, 182)

MARGIN = 64
AI_NOTE = "Zdjęcia przekształcone przez AI"


# Kadr 9:16 idzie do Stories i Reels, gdzie DOLNY pas zasłania interfejs
# aplikacji (pole „wyślij wiadomość", przyciski). Ta sama zasada, co przy
# napisach w spotach: element, którego nie widać, nie istnieje. W kadrach
# feedowych (1:1, 4:5) interfejs nie wchodzi w grafikę, więc zapas wynosi zero.
def safe_bottom(H):
    return 230 if H >= 1900 else 0

# Krój seryfowy do kreacji artykułowej. Poppins jest krojem MARKI i każdy tekst
# nim złożony czyta się jak reklama — a ta kreacja ma czytać się jak tekst.
# Lora leży w repo razem z Poppinsem, bo build ma być powtarzalny na innej
# maszynie; systemowa Georgia byłaby wygodniejsza i nieprzenośna.
def serif(size, weight="Regular"):
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "Lora.ttf"), size)
    f.set_variation_by_name(weight)
    return f


def draw_header(d, img, handle="@adresflow", y=MARGIN):
    """Znak marki w lewym górnym rogu — jak podpis autora, nie jak baner."""
    lg = brand.logo_mark(76)
    img.alpha_composite(lg, (MARGIN, y))
    f_name = brand.font("Poppins-Bold.ttf", 38)
    f_handle = brand.font("Poppins-Medium.ttf", 30)
    x = MARGIN + 76 + 22
    d.text((x, y + 2), "AdresFlow", font=f_name, fill=INK)
    d.text((x, y + 48), handle, font=f_handle, fill=MUTED)
    return y + 110


def fit_cover(path, w, h):
    """Zdjęcie wpisane w prostokąt bez deformacji — przycięte, nie rozciągnięte."""
    im = Image.open(path).convert("RGB")
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r + 0.5), int(im.height * r + 0.5)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def rounded(im, radius=18):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1],
                                           radius=radius, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def footer(d, img, W, H, cta, ai=True):
    """Stopka: kreska, CTA, znak AI. Zawsze na dole, zawsze tak samo."""
    y = H - MARGIN - 96 - safe_bottom(H)
    if ai:
        # NAD kreską, nie obok CTA: linia CTA bywa długa i oba napisy wchodziły
        # na siebie. Znak ma być czytelny, bo to obowiązek, a nie ozdoba.
        f_ai = brand.font("Poppins-Medium.ttf", 24)
        tw = int(d.textlength(AI_NOTE, font=f_ai))
        d.text((W - MARGIN - tw, y - 40), AI_NOTE, font=f_ai, fill=MUTED)
    d.line([(MARGIN, y), (W - MARGIN, y)], fill=RULE, width=2)
    f_cta = brand.font("Poppins-Bold.ttf", 40)
    f_sub = brand.font("Poppins-Medium.ttf", 28)
    d.text((MARGIN, y + 26), "adresflow.com", font=f_cta, fill=INK)
    d.text((MARGIN, y + 74), cta, font=f_sub, fill=MUTED)


def pairs_poster(key, cfg):
    """Dwie kolumny, N wierszy: lewa „tak było", prawa „po".

    Liczba wierszy jest tu argumentem sprzedażowym, nie dekoracją — jedno
    zestawienie czyta się jak szczęśliwy przypadek, trzy jak działające
    narzędzie.
    """
    W, H = cfg.get("size", (1080, 1350))
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    d = ImageDraw.Draw(img)
    y = draw_header(d, img)

    cw = (W - MARGIN * 2 - 28) // 2
    rows = len(cfg["pairs"])

    # Stopień nagłówka DOBIERANY do szerokości kolumny. Przy stałych 42 px
    # „WIZUALIZACJA ZABUDOWY" wychodziła poza kadr i ucinała się na ostatniej
    # literze — a to jest właśnie to słowo, które niesie obietnicę.
    col_size = 42
    while col_size > 26:
        f_col = brand.font("Poppins-Bold.ttf", col_size)
        if max(d.textlength(cfg["left"], font=f_col),
               d.textlength(cfg["right"], font=f_col)) <= cw:
            break
        col_size -= 1

    d.text((MARGIN, y + 18), cfg["left"], font=f_col, fill=MUTED)
    right = brand.gradient_text(
        cfg["right"], f_col,
        (int(d.textlength(cfg["right"], font=f_col)) + 8, int(col_size * 1.45)))
    img.alpha_composite(right, (MARGIN + cw + 28, y + 18))

    top = y + 96
    # Wiersze WYPEŁNIAJĄ dostępną wysokość, zamiast trzymać stałe proporcje.
    # Przy jednej parze zdjęcia zajmowały jedną trzecią kreacji, a reszta była
    # pustym białym polem — w feedzie to wygląda na pomyłkę, nie na oddech.
    # `fit_cover` przycina, więc wyższy kadr nie deformuje zdjęcia.
    avail = (H - MARGIN - 96 - 60 - safe_bottom(H)) - top
    ch = (avail - (rows - 1) * 24) // rows
    ch = max(200, min(ch, int(cw * 1.25)))
    for i, (a, b) in enumerate(cfg["pairs"]):
        ry = top + i * (ch + 24)
        base = os.path.join(ROOT, "assets", cfg.get("dir", "photos"))
        img.alpha_composite(rounded(fit_cover(os.path.join(base, a), cw, ch)),
                            (MARGIN, ry))
        img.alpha_composite(rounded(fit_cover(os.path.join(base, b), cw, ch)),
                            (MARGIN + cw + 28, ry))

    footer(d, img, W, H, cfg["cta"])
    out = os.path.join(OUT, f"{key}.png")
    img.convert("RGB").save(out, quality=95)
    return out, rows


def chat_full_poster(key, cfg):
    """Zrzut rozmowy NA CAŁY KADR + pasek z pointą u dołu.

    Różnica wobec wariantu z nagłówkiem marki: tutaj nic nie zdradza reklamy,
    dopóki widz nie dojdzie do paska. Kreacja ma czytać się jak zrzut ekranu
    podesłany przez znajomego — a zrzut ekranu nie ma białego marginesu ani
    logo u góry.

    Rozmowa jest w kadrze wideo dosunięta do dołu, więc sklejamy pasek nagłówka
    z pasem OSTATNICH wiadomości: pointę niesie ostatnia wiadomość i to ona musi
    wylądować tuż nad paskiem.
    """
    W, H = cfg.get("size", (1080, 1350))
    src = os.path.join(SCREENS, cfg["clip"])
    if not os.path.exists(src):
        raise SystemExit(f"Brak {src} — uruchom: python3 tools/messenger.py --all")
    frame = os.path.join(TMP, f"{key}-frame.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f'{cfg["at"]}',
                    "-i", src, "-frames:v", "1", frame], check=True)
    full = Image.open(frame).convert("RGB")

    band_h = int(H * cfg.get("band", 0.30))
    head_h = 220
    msgs_h = H - band_h - head_h
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    img.paste(full.crop((0, 200, 1080, 200 + head_h)), (0, 0))
    # Do 1580, nie do 1750: między ostatnią chmurką a paskiem wpisywania jest
    # 190 px dolnego odstępu (dodanego, żeby w Reels wiadomość nie wpadła pod
    # interfejs). W statyku ten odstęp to pusty beż nad paskiem marki.
    img.paste(full.crop((0, 1580 - msgs_h, 1080, 1580)), (0, head_h))
    d = ImageDraw.Draw(img)

    by = H - band_h
    d.rectangle([0, by, W, H], fill=brand.BG + (255,))
    size = brand.fit_size(cfg["head"], start=76, max_w=W - MARGIN * 2)
    f_head = brand.font("Poppins-Bold.ttf", size)
    lh = int(size * 1.20)
    block = lh * len(cfg["head"]) + 52
    # Tekst wyśrodkowany w części paska NAD zapasem, nie w całym pasku.
    ty = by + ((band_h - safe_bottom(H)) - block) // 2
    for i, line in enumerate(cfg["head"]):
        if i == cfg.get("accent", -1):
            g = brand.gradient_text(line, f_head,
                                    (int(d.textlength(line, font=f_head)) + 8,
                                     int(size * 1.4)))
            img.alpha_composite(g, (MARGIN, ty + i * lh))
        else:
            d.text((MARGIN, ty + i * lh), line, font=f_head, fill=brand.TEXT)
    f_cta = brand.font("Poppins-Medium.ttf", 30)
    cy = ty + len(cfg["head"]) * lh + 14
    d.text((MARGIN, cy), cfg["cta"], font=f_cta, fill=brand.TEXT2)
    lg = brand.logo_mark(58)
    img.alpha_composite(lg, (W - MARGIN - 58, cy - 8))

    out = os.path.join(OUT, f"{key}.png")
    img.convert("RGB").save(out, quality=95)
    return out, 1


def chat_poster(key, cfg):
    """Zrzut rozmowy jako dowód + jedno zdanie pointy.

    Kadr bierzemy z WYRENDEROWANEJ kompozycji messengera, a nie rysujemy od
    nowa — inaczej statyk i wideo rozjechałyby się przy pierwszej zmianie
    treści rozmowy.
    """
    W, H = cfg.get("size", (1080, 1350))
    src = os.path.join(SCREENS, cfg["clip"])
    if not os.path.exists(src):
        raise SystemExit(f"Brak {src} — uruchom najpierw: python3 tools/messenger.py --all")
    frame = os.path.join(TMP, f"{key}-frame.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f'{cfg["at"]}',
                    "-i", src, "-frames:v", "1", frame], check=True)

    img = Image.new("RGBA", (W, H), PAPER + (255,))
    d = ImageDraw.Draw(img)
    y = draw_header(d, img)

    size = brand.fit_size(cfg["head"], start=64, max_w=W - MARGIN * 2)
    f_head = brand.font("Poppins-Bold.ttf", size)
    for i, line in enumerate(cfg["head"]):
        ly = y + 14 + i * int(size * 1.24)
        if i == cfg.get("accent", -1):
            g = brand.gradient_text(line, f_head,
                                    (int(d.textlength(line, font=f_head)) + 8,
                                     int(size * 1.4)))
            img.alpha_composite(g, (MARGIN, ly))
        else:
            d.text((MARGIN, ly), line, font=f_head, fill=INK)

    top = y + 14 + len(cfg["head"]) * int(size * 1.24) + 34

    # Rozmowa jest w kadrze wideo dosunięta do DOŁU, więc środek ekranu to pusty
    # beż. Zwykłe przycięcie od góry pokazywało nagłówek i pierwszą wiadomość,
    # a pointa — ostatnia wiadomość klienta — wypadała poza kreację.
    # Sklejamy więc pasek nagłówka z paskiem ostatnich wiadomości i wycinamy to,
    # czego i tak nikt nie czyta.
    full = Image.open(frame).convert("RGB")
    head_strip = full.crop((0, 200, 1080, 420))     # nazwa wątku i „online"
    msgs_strip = full.crop((0, 980, 1080, 1660))    # ostatnie chmurki
    shot = Image.new("RGB", (1080, head_strip.height + msgs_strip.height))
    shot.paste(head_strip, (0, 0))
    shot.paste(msgs_strip, (0, head_strip.height))

    sw = W - MARGIN * 2
    avail_h = H - MARGIN - 96 - 60 - top
    sh = int(shot.height * sw / shot.width)
    shot = shot.resize((sw, sh), Image.LANCZOS)
    if sh > avail_h:
        shot = shot.crop((0, 0, sw, avail_h))
    img.alpha_composite(rounded(shot, 28), (MARGIN, top))

    footer(d, img, W, H, cfg["cta"], ai=False)
    out = os.path.join(OUT, f"{key}.png")
    img.convert("RGB").save(out, quality=95)
    return out, 1


def article_poster(key, cfg):
    """Kreacja w układzie ARTYKUŁU, tak jak wygląda on na telefonie.

    Nie ma tu znaku marki u góry i to jest celowe: nagłówek marki na samej
    górze zdradza reklamę, zanim widz przeczyta pierwsze zdanie, i kreacja
    przestaje działać. Marka wchodzi na końcu, tam gdzie w tekście redakcyjnym
    stoi stopka.

    Czego tu NIE MA i nie będzie: nazwy istniejącej redakcji, jej logo, adresu
    ani nazwiska dziennikarza. Nazwa cudzego tytułu na naszej grafice to
    podszycie się pod jego markę, a wymyślony autor to wymyślony człowiek —
    jedno i drugie zostawia po sobie ślad, którego nie da się odkręcić.
    Dopisek „materiał promocyjny" u dołu jest z tego samego powodu obowiązkowy:
    reklama musi dać się rozpoznać jako reklama.
    """
    W, H = cfg.get("size", (1080, 1350))
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    d = ImageDraw.Draw(img)

    # Nadtytuł działu — tak jak w serwisie, wersalikami i z rozstrzeleniem.
    f_kick = brand.font("Poppins-Bold.ttf", 26)
    brand.draw_tracked(d, (MARGIN, MARGIN + 4), cfg["section"], f_kick,
                       ACCENT_INK, 4)

    y = MARGIN + 62
    size = 74
    while size > 46:
        f_head = serif(size, "Bold")
        if max(d.textlength(l, font=f_head) for l in cfg["head"]) <= W - MARGIN * 2:
            break
        size -= 2
    lh = int(size * 1.24)
    for i, line in enumerate(cfg["head"]):
        d.text((MARGIN, y + i * lh), line, font=f_head, fill=INK)
    y += len(cfg["head"]) * lh + 16

    f_meta = brand.font("Poppins-Medium.ttf", 26)
    d.text((MARGIN, y), cfg["meta"], font=f_meta, fill=MUTED)
    y += 52

    cw = W - MARGIN * 2
    f_body = serif(32, "Regular")
    body_lines = wrap(d, " ".join(cfg["body"]), f_body, cw)
    body_h = len(body_lines) * 46 + 30
    ch = max(240, H - MARGIN - 92 - safe_bottom(H) - body_h - y - 28)
    img.alpha_composite(rounded(fit_cover(
        os.path.join(ROOT, "assets", cfg.get("dir", "photos"), cfg["photo"]), cw, ch), 10),
                        (MARGIN, y))
    f_cap = brand.font("Poppins-Medium.ttf", 22)
    y += ch + 10
    d.text((MARGIN, y), cfg["caption"], font=f_cap, fill=MUTED)
    y += 42

    for line in body_lines:
        d.text((MARGIN, y), line, font=f_body, fill=(55, 65, 81))
        y += 46

    # Stopka: oznaczenie materiału + marka. Dopiero tutaj.
    fy = H - MARGIN - 52 - safe_bottom(H)
    d.line([(MARGIN, fy - 22), (W - MARGIN, fy - 22)], fill=RULE, width=2)
    f_foot = brand.font("Poppins-Bold.ttf", 24)
    brand.draw_tracked(d, (MARGIN, fy), "MATERIAŁ PROMOCYJNY", f_foot, MUTED, 3)
    f_dom = brand.font("Poppins-Bold.ttf", 30)
    dw = int(d.textlength("adresflow.com", font=f_dom))
    d.text((W - MARGIN - dw, fy - 4), "adresflow.com", font=f_dom, fill=INK)
    return _save(img, key)


def wrap(d, text, fnt, width):
    """Łamanie akapitu na wiersze mieszczące się w zadanej szerokości.

    Ręczne dzielenie tekstu w słowniku wygląda na wygodne, dopóki nie zmieni się
    stopień pisma albo szerokość kolumny — wtedy ostatnie słowo każdego wiersza
    wychodzi poza kadr i nikt tego nie zauważa, bo copy „przecież było dobre".
    """
    out, line = [], ""
    for word in text.split():
        probe = f"{line} {word}".strip()
        if d.textlength(probe, font=fnt) <= width or not line:
            line = probe
        else:
            out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def _save(img, key):
    out = os.path.join(OUT, f"{key}.png")
    img.convert("RGB").save(out, quality=95)
    return out, 1


POSTERS = {
    # Wzorzec „how it started / 40 seconds later" — układ sprawdzony w tej
    # kategorii. „60 sekund" to nie chwyt: `data.ts` opisuje Home Staging jako
    # „do 10 zdjęć w 60 sekund".
    # Materiał v2 (2026-09-05): 4000x2252 zamiast 1600x900.
    "hs-pary": {
        "kind": "pairs", "dir": "photos-v2",
        "left": "TAK BYŁO", "right": "60 SEKUND PÓŹNIEJ",
        "pairs": [("HomeStaging 1a.jpg", "HomeStaging 1b.png"),
                  ("HomeStaging 2a.jpg", "HomeStaging 2b.png"),
                  ("HomeStaging 3a.jpg", "HomeStaging 3b.png")],
        "cta": "Home staging z Twojego zdjęcia · 15 kredytów na start",
    },
    # ── Kadr 9:16 — Stories, Reels, cały ekran telefonu ──────────────────
    # Najwyższy kadr, jaki daje telefon: mieści o wiersz więcej par i pełny
    # akapit tekstu. Dół ma zapas 230 px pod interfejs aplikacji.
    "hs-pary-pion": {
        "kind": "pairs", "size": (1080, 1920), "dir": "photos-v2",
        "left": "TAK BYŁO", "right": "60 SEKUND PÓŹNIEJ",
        "pairs": [("HomeStaging 1a.jpg", "HomeStaging 1b.png"),
                  ("HomeStaging 2a.jpg", "HomeStaging 2b.png"),
                  ("HomeStaging 3a.jpg", "HomeStaging 3b.png"),
                  ("HomeStaging 4a.jpg", "HomeStaging 4b.jpg")],
        "cta": "Home staging z Twojego zdjęcia · 15 kredytów na start",
    },
    # Nagłówki NEUTRALNE, bo wiersze pokazują dwa RÓŻNE narzędzia: zabudowę
    # działki i wirtualny remont. „WIZUALIZACJA ZABUDOWY" nad pustym pokojem
    # zamienionym w salon byłaby po prostu nieprawdą — kolumna opisuje wszystkie
    # wiersze naraz, więc albo jedno narzędzie na kreację, albo etykieta ogólna.
    "dzialka-pary-pion": {
        "kind": "pairs", "size": (1080, 1920),
        "left": "PRZED", "right": "PO",
        "pairs": [("dzialka.jpg", "dzialka_po.png"),
                  ("remont_przed.webp", "remont_po-kopia.jpg")],
        "cta": "Zabudowa działki i wirtualny remont · granice działki za 0 kredytów",
    },
    "wa-oferta-pion": {
        "kind": "chat-full", "clip": "screen-wa-oferta-chat.mp4", "at": 6.4,
        "size": (1080, 1920), "band": 0.34,
        "head": ["Klient nie czeka", "trzech dni."], "accent": 1,
        "cta": "Ogłoszenie gotowe w minuty · 15 kredytów na start",
    },
    "wa-wycena-pion": {
        "kind": "chat-full", "clip": "screen-wa-wycena-chat.mp4", "at": 6.4,
        "size": (1080, 1920), "band": 0.34,
        "head": ["Sąsiad dostał wycenę", "od ręki."], "accent": 1,
        "cta": "Ceny z aktów notarialnych · wycena za 0 kredytów",
    },
    "artykul-pion": {
        "kind": "article", "size": (1080, 1920),
        "section": "NIERUCHOMOŚCI",
        "head": ["Agent robił to", "w pięciu programach.", "Teraz robi w jednym."],
        "meta": "4 min czytania",
        "photo": "HomeStaging 1b.png", "dir": "photos-v2",
        "caption": "Zdjęcie po home stagingu — meble te same, zmieniło się światło i porządek.",
        "body": ["Zdjęcia z telefonu, rzut na kartce, granice działki obrysowane",
                 "w edytorze grafiki — przez lata standard w pracy agenta.",
                 "AdresFlow łączy te zadania w jedno narzędzie: home staging ze",
                 "zwykłego zdjęcia, do dziesięciu zdjęć w sześćdziesiąt sekund.",
                 "Rzut 3D powstaje z odręcznego szkicu, etap po etapie: szkic,",
                 "kolorowy plan 2D, render. Na zdjęciu pustej działki można",
                 "obrysować granice i pokazać, co może na niej stanąć.",
                 "Wycena pobiera ceny z aktów notarialnych, a nie z ogłoszeń —",
                 "razem z księgą wieczystą jest dostępna bez opłat."],
    },
    "hs-pary-kwadrat": {
        "kind": "pairs", "size": (1080, 1080), "dir": "photos-v2",
        "left": "TAK BYŁO", "right": "60 SEKUND PÓŹNIEJ",
        "pairs": [("HomeStaging 1a.jpg", "HomeStaging 1b.png"),
                  ("HomeStaging 4a.jpg", "HomeStaging 4b.jpg")],
        "cta": "Home staging z Twojego zdjęcia · 15 kredytów na start",
    },
    # Nowa kreacja na v2: ten sam kadr w stanie PUSTYM i URZĄDZONYM.
    # Możliwa dopiero teraz, bo „Pusty Pokój" przyszedł z produkcji jako te
    # same ujęcia co home staging.
    "pusty-pary": {
        "kind": "pairs", "size": (1080, 1350), "dir": "photos-v2",
        "left": "PUSTY POKÓJ", "right": "PO ARANŻACJI",
        "pairs": [("PustyPokoj 1b.png", "HomeStaging 1b.png"),
                  ("PustyPokoj 2b.png", "HomeStaging 2b.png"),
                  ("PustyPokoj 3b.png", "HomeStaging 3b.png")],
        "cta": "Pusty pokój i home staging · 15 kredytów na start",
    },
    "dzialka-pary": {
        "kind": "pairs", "size": (1080, 1080), "ratio": 0.66,
        "left": "DZIAŁKA", "right": "WIZUALIZACJA ZABUDOWY",
        "pairs": [("dzialka.jpg", "dzialka_po.png")],
        "cta": "Pokaż potencjał działki · zaznaczenie granic za 0 kredytów",
    },
    "remont-pary": {
        "kind": "pairs", "size": (1080, 1080), "ratio": 0.66,
        "left": "PUSTY POKÓJ", "right": "PO ARANŻACJI",
        "pairs": [("remont_przed.webp", "remont_po-kopia.jpg")],
        "cta": "Wirtualny remont · 15 kredytów na start",
    },
    "wa-oferta-statyk": {
        "kind": "chat-full", "clip": "screen-wa-oferta-chat.mp4", "at": 6.4,
        "head": ["Klient nie czeka", "trzech dni."], "accent": 1,
        "cta": "Ogłoszenie gotowe w minuty · 15 kredytów na start",
    },
    "wa-wycena-statyk": {
        "kind": "chat-full", "clip": "screen-wa-wycena-chat.mp4", "at": 6.4,
        "head": ["Sąsiad dostał wycenę", "od ręki."], "accent": 1,
        "cta": "Ceny z aktów notarialnych · wycena za 0 kredytów",
    },
    "artykul": {
        "kind": "article",
        "section": "NIERUCHOMOŚCI",
        "head": ["Agent robił to", "w pięciu programach.", "Teraz robi w jednym."],
        "meta": "4 min czytania",
        "photo": "HomeStaging 1b.png", "dir": "photos-v2",
        "caption": "Zdjęcie po home stagingu — meble te same, zmieniło się światło i porządek.",
        "body": ["Zdjęcia z telefonu, rzut na kartce, granice działki obrysowane",
                 "w edytorze grafiki — przez lata standard w pracy agenta. AdresFlow",
                 "łączy te zadania w jedno narzędzie: home staging ze zwykłego zdjęcia",
                 "(do 10 zdjęć w 60 sekund), rzut 3D z odręcznego szkicu, wizualizację",
                 "zabudowy działki, a także wycenę z aktów notarialnych i księgę",
                 "wieczystą — te dwa ostatnie bez opłat."],
    },
    "artykul-kwadrat": {
        "kind": "article", "size": (1080, 1080),
        "section": "NIERUCHOMOŚCI",
        "head": ["Agent robił to", "w pięciu programach."],
        "meta": "4 min czytania",
        "photo": "HomeStaging 3b.png", "dir": "photos-v2",
        "caption": "Home staging: te same meble, inne światło i porządek.",
        "body": ["AdresFlow łączy w jednym narzędziu home staging, rzuty 3D,",
                 "wizualizacje działek, wycenę z aktów notarialnych i księgi",
                 "wieczyste. Dwa ostatnie bez opłat."],
    },
}

KINDS = {"pairs": pairs_poster, "chat": chat_poster,
         "chat-full": chat_full_poster, "article": article_poster}


KIND_LABEL = {
    "pairs": "zestawienie przed/po",
    "chat": "zrzut rozmowy",
    "chat-full": "zrzut rozmowy na cały kadr",
    "article": "układ artykułu (mobile)",
}
# Skład AI kreacji. Zrzut rozmowy jest HTML-em — nie jest treścią AI, tak samo
# jak ekrany produktu w spotach. Nie oznaczamy wszystkiego jak leci, bo
# rozmycie granicy osłabia przekaz i utrudnia obronę rejestru.
AI_KIND = {"pairs": True, "article": True, "chat": False, "chat-full": False}


def write_readme(made):
    lines = [
        "# AdresFlow — statyczne kreacje\n",
        "Generuje `../../tools/posters.py`. Zmiana copy nie kosztuje kredytów.\n",
        "| Plik | Format | Rodzaj | Treści AI |", "|---|---|---|---|",
    ]
    for k, path, w, h in made:
        kind = POSTERS[k]["kind"]
        ai = ("zdjęcia przekształcone przez AdresFlow"
              if AI_KIND[kind] else "brak — kompozycja HTML")
        lines.append(f"| `{k}.png` | {w}×{h} | {KIND_LABEL[kind]} | {ai} |")
    lines += [
        "\n## Przed publikacją\n",
        "- **Art. 50 ust. 4 AI Act dotyczy też grafiki.** Kreacje ze zdjęciami "
        "przekształconymi przez AI mają znak w kadrze; przy publikacji włącz "
        "dodatkowo przełącznik treści AI na platformie — tak samo jak przy "
        "spotach (`../OZNACZENIA-AI.md`).",
        "- **`artykul.png` jest w uk\u0142adzie artyku\u0142u** \u2014 tak jak wygl\u0105da on na "
        "telefonie \u2014 i to jest zamierzone: znak marki u g\u00f3ry zdradza\u0142by reklam\u0119, "
        "zanim widz przeczyta pierwsze zdanie. Nie ma tam natomiast nazwy \u017cadnej "
        "istniej\u0105cej redakcji, jej logo ani nazwiska dziennikarza \u2014 cudzy tytu\u0142 "
        "na naszej grafice to podszycie si\u0119 pod jego mark\u0119, a wymy\u015blony autor to "
        "wymy\u015blony cz\u0142owiek. Dopisek **MATERIA\u0141 PROMOCYJNY** u do\u0142u jest "
        "obowi\u0105zkowy: reklama musi da\u0107 si\u0119 rozpozna\u0107 jako reklama.",
        "- **60 sekund** ma pokrycie w `data.ts` — Home Staging: "
        "\u201edo 10 zdj\u0119\u0107 w 60 sekund\u201d.",
        "- Pary przed/po to **prawdziwe wyniki AdresFlow**, nie generacje "
        "zrobione na potrzeby reklamy.\n",
    ]
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main(keys):
    keys = keys or list(POSTERS)
    made = []
    for k in keys:
        if k not in POSTERS:
            raise SystemExit(f"Nie znam kreacji '{k}'. Dostępne: {', '.join(POSTERS)}")
        cfg = POSTERS[k]
        path, rows = KINDS[cfg["kind"]](k, cfg)
        im = Image.open(path)
        made.append((k, path, im.width, im.height))
        print(f"   {k:22} {im.width}x{im.height}  {os.path.basename(path)}")
    if len(keys) == len(POSTERS):
        write_readme(made)
        print(f"\n   rejestr → final/static/README.md")


if __name__ == "__main__":
    main(sys.argv[1:])
