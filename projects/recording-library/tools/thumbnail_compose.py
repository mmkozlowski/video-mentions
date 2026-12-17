#!/usr/bin/env python3.13
"""Składacz miniatur YouTube (dawniej compose_v3.py z ~/Youtube Projects/_miniatury, od 17.12.2026 w repo).

Realne zdjęcie tematu + duże zdjęcie prowadzącego + wielkie hasło na dole. Każdy odcinek ma własny kolor akcentu
i własne tło. Piksele twarzy bez zmian — tylko skala i światło konturowe w kolorze akcentu.

  python3.13 tools/thumbnail_compose.py specs.json     (lista specyfikacji)

spec: {
  "bg": "v3/doram.png", "out": ".../okladka-doram-v3-C.jpg",
  "words": [["10 ", "accent"], ["MINUT", "white"]],   # hasło jako segmenty; łamane w 2 linie, gdy 1 oblewa M4
  "lines": [[["DANE SĄ ", "white"]], [["W GŁOWACH?", "accent"]]],   # albo linie podane ręcznie (zamiast words)
  "kicker": "zamiast kilku dni",                       # opcjonalnie, pigułka nad hasłem
  "accent": "#F5A623",
  "person": {"cut": "cut-zaskoczenie.png", "scale": 1.35, "cx": 0.74, "top": 20},  # brak = wariant „sam obiekt”
  "text_w": 1000, "max_size": 200, "badges": ["Open Mercato", "Claude Code", "Codex"]
}
Ścieżki względne (bg, person.cut, logo, font) liczone od katalogu zasobów: $THUMB_ASSETS albo ~/Youtube Projects/_miniatury.

M4: wysokość liter hasła (wersalik „H” w kroju hasła) ≥ 12% wysokości kadru (86 px przy 720). Jedna linia, która tego
nie spełnia, jest łamana w dwie o wyrównanej długości (`fit_lines`); wynik i wysokość wypisuje się przy „ok”.
"""
import json
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

ASSETS = Path(os.path.expanduser(os.environ.get("THUMB_ASSETS", "~/Youtube Projects/_miniatury")))
HERE = ASSETS   # zgodność z kodem, który wykonuje źródło compose_v3 i czyta ns["HERE"]
W, H = 1280, 720
FONT = str(ASSETS / "PlusJakartaSans-800.ttf")
INK = (17, 28, 24)
M4_MIN_SHARE = 0.12
LINE_SPACING = 1.02
BOTTOM_MARGIN = 46
MIN_SIZE = 40
LOGOS = {"Open Mercato": "open-mercato.png", "Excel": "excel.png", "Telegram": "telegram.png", "Claude Code": "claude.png", "Codex": "codex.png", "ChatGPT": "codex.png", "Obsidian": "obsidian.png", "Hostinger": "hostinger.png"}


def add_badges(canvas, names, x=32, y=30, bh=62):
    """Odznaki narzędzi z oryginalnym logo (wytyczne §13) — lewy górny róg, bo dół zajmuje hasło."""
    f = font(27)
    for name in names:
        logo = Image.open(ASSETS / "logo" / LOGOS[name]).convert("RGBA")
        lh = 36
        logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
        bw = 16 + logo.width + 11 + int(f.getlength(name)) + 20
        b = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(255, 255, 255))
        b.alpha_composite(logo, (16, (bh - lh) // 2))
        d.text((16 + logo.width + 11, bh / 2), name, font=f, fill=INK, anchor="lm")
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 150), (x + 2, y + 6), b.getchannel("A"))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
        canvas.alpha_composite(b, (x, y))
        x += bw + 12


def add_calendar(canvas, accent, x, y, days=4, start=0, title=None, w=440):
    """Kartka kalendarza na tydzień: `days` dni przekreślonych na czerwono — czytelne w małej miniaturze.
    `title` nadpisuje nagłówek (domyślnie „N DNI KLEPANIA”), `w` poszerza kartkę pod dłuższy nagłówek."""
    h, pad = 190, 16
    title = title or f"{days} DNI KLEPANIA"
    tf = font(30)
    while tf.getlength(title) > w - 32 and tf.size > 20:
        tf = font(tf.size - 1)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=20, fill=(255, 255, 255))
    d.rounded_rectangle((0, 0, w - 1, 58), radius=20, fill=accent)
    d.rectangle((0, 36, w - 1, 58), fill=accent)
    d.text((w / 2, 30), title, font=tf, fill=INK, anchor="mm")
    cw = (w - 2 * pad) / 7
    fl = font(20)
    for i, lab in enumerate("PWŚCPSN"):
        x0 = pad + cw * i + 4; x1 = x0 + cw - 8; y0, y1 = 96, 170
        d.text(((x0 + x1) / 2, 78), lab, font=fl, fill=(110, 120, 115), anchor="mm")
        hit = start <= i < start + days
        d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=(255, 228, 228) if hit else (238, 241, 239))
        if hit:
            m = 10
            d.line((x0 + m, y0 + m, x1 - m, y1 - m), fill=(220, 30, 45), width=8)
            d.line((x0 + m, y1 - m, x1 - m, y0 + m), fill=(220, 30, 45), width=8)
    card = card.rotate(-3, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 170), (x + 6, y + 12), card.getchannel("A"))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    canvas.alpha_composite(card, (x, y))


def add_bom(canvas, accent, x, bottom, label="BOM", product="Stół ogrodowy", items=(("Blat", "×1"), ("Nogi", "×4"), ("Materiał", "2,4 m"), ("Śruby M8", "×16"), ("Lakier", "0,5 l"))):
    """Kartka BOM: wyrób na górze, pod nim materiały z ilościami — przykład modułu z produkcji."""
    w, rowh, pad = 430, 50, 18
    h = 78 + rowh * len(items) + 14
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=(250, 248, 242))
    d.rounded_rectangle((0, 0, w - 1, 62), radius=18, fill=INK)
    d.rectangle((0, 40, w - 1, 62), fill=INK)
    fl = font(30)
    d.text((pad, 31), label, font=fl, fill=accent, anchor="lm")
    d.text((pad + fl.getlength(label) + 12, 31), product, font=font(28), fill=(255, 255, 255), anchor="lm")
    fi = font(28)
    for i, (name, qty) in enumerate(items):
        cy = 78 + rowh * i + rowh / 2
        d.ellipse((pad, cy - 6, pad + 12, cy + 6), fill=accent)
        d.text((pad + 26, cy), name, font=fi, fill=INK, anchor="lm")
        d.text((w - pad, cy), qty, font=fi, fill=(90, 100, 95), anchor="rm")
        if i:
            d.line((pad, cy - rowh / 2, w - pad, cy - rowh / 2), fill=(225, 222, 214), width=2)
    card = card.rotate(3, resample=Image.BICUBIC, expand=True)
    y = int(bottom - card.height)
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 170), (x + 6, y + 12), card.getchannel("A"))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    canvas.alpha_composite(card, (x, y))


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def bottom_shade(canvas, strength):
    grad = Image.new("L", (1, H))
    for y in range(H):
        t = max(0.0, (y - H * 0.40) / (H * 0.60))
        grad.putpixel((0, y), int(255 * strength * t ** 1.3))
    grad = grad.resize((W, H))
    return Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), canvas, grad)


def add_person(canvas, spec, accent):
    person = Image.open(ASSETS / spec["cut"]).convert("RGBA")
    th = int(H * spec.get("scale", 1.35))
    tw = int(person.width * th / person.height)
    person = person.resize((tw, th), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))
    rgb, alpha = person.convert("RGB"), person.getchannel("A")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    x, y = int(W * spec.get("cx", 0.74) - tw / 2), spec.get("top", 20)
    mask = Image.new("L", (W, H), 0)
    mask.paste(alpha, (x, y))
    # cień oddzielający postać od tła
    sh = mask.filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.55))
    base = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), canvas, ImageChops.offset(sh, -18, 0))
    # kontur światła w kolorze odcinka
    eroded = alpha.filter(ImageFilter.MinFilter(11))
    rim = ImageChops.subtract(alpha, eroded).filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.55))
    rgb = Image.composite(Image.new("RGB", rgb.size, accent), rgb, rim)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(Image.merge("RGBA", (*rgb.split(), alpha)), (x, y))
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


def font(size):
    return ImageFont.truetype(FONT, size)


def cap_height(f):
    """Wysokość wersalika (bez ogonków i kresek) — tym mierzymy M4, tak samo jak weryfikator okładek."""
    top, bottom = f.getbbox("H")[1], f.getbbox("H")[3]
    return bottom - top


def line_text(line):
    return "".join(text for text, _ in line)


def split_segments(words):
    """Segmenty [tekst, kolor] → słowa (tekst z końcową spacją, kolor), żeby łamać między słowami, także w segmencie."""
    tokens = []
    for text, color in words:
        if text.startswith(" ") and tokens and not tokens[-1][0].endswith(" "):
            tokens[-1][0] += " "
        parts = [part for part in text.split(" ") if part]
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            tokens.append([part + ("" if last and not text.endswith(" ") else " "), color])
    return tokens


def join_tokens(tokens):
    """Słowa → segmenty jednej linii (sąsiednie w tym samym kolorze sklejone, bez spacji na końcu linii)."""
    line = []
    for text, color in tokens:
        if line and line[-1][1] == color:
            line[-1][0] += text
        else:
            line.append([text, color])
    if line:
        line[-1][0] = line[-1][0].rstrip()
        if not line[-1][0]:
            line.pop()
    return [tuple(segment) for segment in line]


def balanced_two_lines(words, measure):
    """Podział hasła na 2 linie o najmniejszej szerokości dłuższej z nich (balans). Linia nie kończy się słowem
    1–2-literowym („NA”, „W” — sierotka), chyba że inaczej się nie da. None, gdy nie ma gdzie złamać."""
    tokens = split_segments(words)
    candidates = []
    for cut in range(1, len(tokens)):
        if not tokens[cut - 1][0].endswith(" "):
            continue   # słowo sklejone z dwóch kolorów („W GŁO” + „WACH”) — nie łamiemy w środku
        lines = [join_tokens(tokens[:cut]), join_tokens(tokens[cut:])]
        orphan = len(tokens[cut - 1][0].strip(" ,.;:!?")) <= 2
        candidates.append((orphan, max(measure(line_text(line)) for line in lines), cut, lines))
    return min(candidates, key=lambda c: c[:3])[3] if candidates else None


def fit_size(lines, max_w, max_size):
    """Największy krój (krok 2 px), w którym każda linia mieści się w max_w razem z obrysem."""
    size = max_size
    while size > MIN_SIZE:
        f = font(size)
        if all(f.getbbox(line_text(line), stroke_width=size // 22)[2] <= max_w for line in lines):
            return f
        size -= 2
    return font(size)


def fit_lines(spec, frame_h=H):
    """Linie hasła i krój. Ręczne `lines` — bez zmian; `words` — 1 linia, a gdy jej litery < M4, balans w 2 linie
    (bierzemy 2 linie, gdy dają większe litery). Zwraca (lines, font, m4 = {cap_px, share, ok, lines})."""
    max_w, max_size = spec.get("text_w", 1000), spec.get("max_size", spec.get("size", 200))
    if spec.get("lines"):
        lines = [[tuple(segment) for segment in line] for line in spec["lines"]]
        f = fit_size(lines, max_w, max_size)
    else:
        lines = [[tuple(segment) for segment in spec["words"]]]
        f = fit_size(lines, max_w, max_size)
        if cap_height(f) < M4_MIN_SHARE * frame_h:
            probe = font(100)
            two = balanced_two_lines(spec["words"], lambda text: probe.getlength(text))
            if two:
                f2 = fit_size(two, max_w, max_size)
                if cap_height(f2) > cap_height(f):
                    lines, f = two, f2
    cap = cap_height(f)
    return lines, f, {"cap_px": cap, "share": round(cap / frame_h, 3), "ok": cap >= M4_MIN_SHARE * frame_h,
                      "lines": len(lines)}


def compose(spec):
    accent = hex_rgb(spec["accent"])
    canvas = Image.open(ASSETS / spec["bg"]).convert("RGB").resize((W, H), Image.LANCZOS)
    canvas = ImageEnhance.Brightness(canvas).enhance(spec.get("bg_light", 0.82 if spec.get("person") else 0.95))
    if spec.get("person"):
        canvas = add_person(canvas, spec["person"], accent)
    canvas = bottom_shade(canvas, spec.get("shade", 0.85))
    canvas = canvas.convert("RGBA")

    x0 = 40   # prawy dolny róg wolny pod czas trwania (text_w ≤ 1000)
    lines, f, m4 = fit_lines(spec)
    stroke = max(4, f.size // 22)
    ascent, _ = f.getmetrics()
    line_h = int(f.size * LINE_SPACING)
    y_first = H - BOTTOM_MARGIN - ascent - line_h * (len(lines) - 1)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for index, line in enumerate(lines):
        x, y = x0, y_first + line_h * index
        for text, color in line:
            fill = accent if color == "accent" else (255, 255, 255)
            d.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += d.textlength(text, font=f)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 170), (0, 0), layer.getchannel("A"))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)), (4, 10))
    canvas.alpha_composite(layer)

    top_of_words = y_first + f.getbbox(line_text(lines[0]))[1]
    if spec.get("bom"):
        add_bom(canvas, accent, x0, top_of_words - (78 if spec.get("kicker") else 14), **(spec["bom"] if isinstance(spec["bom"], dict) else {}))
    elif spec.get("calendar"):
        add_calendar(canvas, accent, x0, top_of_words - 222, **spec["calendar"])
    if spec.get("kicker") and not spec.get("calendar"):
        kf = font(spec.get("kicker_size", 40))
        l, t, r, b = kf.getbbox(spec["kicker"])
        pw, ph = r - l + 44, b - t + 26
        pill = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=14, fill=accent)
        pd.text((22 - l, 13 - t), spec["kicker"], font=kf, fill=INK)
        canvas.alpha_composite(pill, (x0 + 6, top_of_words - ph - 18))

    if spec.get("badges"):
        add_badges(canvas, spec["badges"])

    canvas.convert("RGB").save(spec["out"], "JPEG", quality=90, optimize=True)
    verdict = "✓" if m4["ok"] else "✗"
    print(f"ok {spec['out']} · krój {f.size} · {m4['lines']} lin. · litery {m4['cap_px']} px = {m4['share']:.1%} (M4 {verdict})")
    return m4


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    for spec in json.loads(Path(argv[0]).read_text(encoding="utf-8")):
        if (ASSETS / spec["bg"]).exists():
            compose(spec)
        else:
            print("brak tła", spec["bg"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
