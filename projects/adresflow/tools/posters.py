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

from PIL import Image, ImageDraw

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
    y = H - MARGIN - 96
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
    avail = (H - MARGIN - 96 - 60) - top
    ch = (avail - (rows - 1) * 24) // rows
    ch = max(200, min(ch, int(cw * 1.25)))
    for i, (a, b) in enumerate(cfg["pairs"]):
        ry = top + i * (ch + 24)
        img.alpha_composite(rounded(fit_cover(os.path.join(PHOTOS, a), cw, ch)),
                            (MARGIN, ry))
        img.alpha_composite(rounded(fit_cover(os.path.join(PHOTOS, b), cw, ch)),
                            (MARGIN + cw + 28, ry))

    footer(d, img, W, H, cfg["cta"])
    out = os.path.join(OUT, f"{key}.png")
    img.convert("RGB").save(out, quality=95)
    return out, rows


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
    """Karta advertorialowa — NIE imitacja portalu.

    Świadomie nie udaje artykułu w mediach: bez nazwy redakcji, bez daty
    publikacji, bez nazwiska dziennikarza, z etykietą „MATERIAŁ WŁASNY"
    u góry. Grafika, która wygląda na tekst redakcyjny, jest sfabrykowaną
    prasą — a jeśli podszywa się pod istniejący tytuł, to podszycie się pod
    cudzą markę. Gdy powstanie prawdziwa publikacja, jej zrzut zastąpi tę
    kreację i będzie wart dziesięć razy więcej.
    """
    W, H = cfg.get("size", (1080, 1350))
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    d = ImageDraw.Draw(img)

    f_kicker = brand.font("Poppins-Bold.ttf", 26)
    label = "MATERIAŁ WŁASNY ADRESFLOW"
    tw = int(d.textlength(label, font=f_kicker))
    brand.pill(d, [MARGIN, MARGIN, MARGIN + tw + 56, MARGIN + 58], 29,
               brand.ACCENT + (28,))
    d.text((MARGIN + 28, MARGIN + 13), label, font=f_kicker, fill=ACCENT_INK)

    y = MARGIN + 100
    size = brand.fit_size(cfg["head"], start=78, max_w=W - MARGIN * 2)
    f_head = brand.font("Poppins-Bold.ttf", size)
    for i, line in enumerate(cfg["head"]):
        ly = y + i * int(size * 1.22)
        if i == cfg.get("accent", -1):
            g = brand.gradient_text(line, f_head,
                                    (int(d.textlength(line, font=f_head)) + 8,
                                     int(size * 1.4)))
            img.alpha_composite(g, (MARGIN, ly))
        else:
            d.text((MARGIN, ly), line, font=f_head, fill=INK)
    y += len(cfg["head"]) * int(size * 1.22) + 26

    f_lead = brand.font("Poppins-Medium.ttf", 34)
    for line in cfg["lead"]:
        d.text((MARGIN, y), line, font=f_lead, fill=MUTED)
        y += 48
    y += 22

    # Zdjęcie dostaje RESZTĘ miejsca, a nie stałe 9:16. Przy stałej wysokości
    # wypunktowanie wychodziło poza kadr i ostatnie zdanie było ucięte w połowie
    # — czyli dokładnie w miejscu, w którym pada twarda liczba.
    cw = W - MARGIN * 2
    bullets_h = len(cfg["bullets"]) * 50 + 30
    ch = max(220, H - MARGIN - 96 - 60 - bullets_h - y - 30)
    img.alpha_composite(rounded(fit_cover(os.path.join(PHOTOS, cfg["photo"]), cw, ch)),
                        (MARGIN, y))
    y += ch + 30

    # Stopień pisma DOBIERANY do najdłuższego punktu, nie stały. Przy 32 px
    # pierwszy punkt („do 10 zdjęć w 60 sekund") wychodził poza prawy margines
    # i ucinał się dokładnie na liczbie, czyli na tym, po co tam jest.
    bul_w = W - MARGIN * 2 - 38
    bul_size = 32
    while bul_size > 22:
        f_bul = brand.font("Poppins-SemiBold.ttf", bul_size)
        if max(d.textlength(b, font=f_bul) for b in cfg["bullets"]) <= bul_w:
            break
        bul_size -= 1
    for b in cfg["bullets"]:
        d.ellipse([MARGIN + 4, y + 13, MARGIN + 18, y + 27], fill=brand.ACCENT)
        d.text((MARGIN + 38, y), b, font=f_bul, fill=INK)
        y += 50

    footer(d, img, W, H, cfg["cta"])
    out = os.path.join(OUT, f"{key}.png")
    img.convert("RGB").save(out, quality=95)
    return out, 1


POSTERS = {
    # Wzorzec „how it started / 40 seconds later" — układ sprawdzony w tej
    # kategorii. „60 sekund" to nie chwyt: `data.ts` opisuje Home Staging jako
    # „do 10 zdjęć w 60 sekund".
    "hs-pary": {
        "kind": "pairs",
        "left": "TAK BYŁO", "right": "60 SEKUND PÓŹNIEJ",
        "pairs": [("przed1.webp", "po1.webp"),
                  ("przed2.webp", "po2.webp"),
                  ("przed3.webp", "po3.webp")],
        "cta": "Home staging z Twojego zdjęcia · 15 kredytów na start",
    },
    "hs-pary-kwadrat": {
        "kind": "pairs", "size": (1080, 1080),
        "left": "TAK BYŁO", "right": "60 SEKUND PÓŹNIEJ",
        "pairs": [("przed1.webp", "po1.webp"),
                  ("przed-CZxYyuvD.webp", "po-CF8Pn4Vn.webp")],
        "cta": "Home staging z Twojego zdjęcia · 15 kredytów na start",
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
        "kind": "chat", "clip": "screen-wa-oferta-chat.mp4", "at": 6.4,
        "head": ["Klient nie czeka", "trzech dni."], "accent": 1,
        "cta": "Ogłoszenie gotowe w minuty · 15 kredytów na start",
    },
    "wa-wycena-statyk": {
        "kind": "chat", "clip": "screen-wa-wycena-chat.mp4", "at": 6.4,
        "head": ["Sąsiad dostał wycenę", "od ręki."], "accent": 1,
        "cta": "Ceny z aktów notarialnych · wycena za 0 kredytów",
    },
    "artykul": {
        "kind": "article",
        "head": ["Dziesięć narzędzi,", "które agent robił", "w pięciu programach."],
        "accent": 2,
        "lead": ["AdresFlow to studio AI dla agentów nieruchomości:",
                 "home staging, rzuty 3D, wizualizacje działek, wyceny",
                 "z rejestru transakcji i księgi wieczyste — w jednym miejscu."],
        "photo": "po1.webp",
        "bullets": ["Home staging ze zwykłego zdjęcia — do 10 zdjęć w 60 sekund",
                    "Rzut 3D z odręcznej kartki, etap po etapie",
                    "Wycena z aktów notarialnych i granice działki — za darmo"],
        "cta": "15 kredytów na start · bez karty",
    },
}

KINDS = {"pairs": pairs_poster, "chat": chat_poster, "article": article_poster}


KIND_LABEL = {
    "pairs": "zestawienie przed/po",
    "chat": "zrzut rozmowy",
    "article": "karta advertorialowa",
}
# Skład AI kreacji. Zrzut rozmowy jest HTML-em — nie jest treścią AI, tak samo
# jak ekrany produktu w spotach. Nie oznaczamy wszystkiego jak leci, bo
# rozmycie granicy osłabia przekaz i utrudnia obronę rejestru.
AI_KIND = {"pairs": True, "article": True, "chat": False}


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
        "- **`artykul.png` NIE jest artykułem prasowym** i nie ma nim być: bez "
        "nazwy redakcji, bez daty, bez autora, z etykietą „MATERIAŁ WŁASNY”. "
        "Gdy powstanie prawdziwa publikacja, jej zrzut zastąpi tę kreację.",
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
