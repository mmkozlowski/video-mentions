#!/usr/bin/env python3.13
"""Okładka rolki / shortu 9:16 v3 (MK 13.12, drugi raz: „okładki za dużo nie mówią […] produkt pokazać, duży napis
(przekreślenie) lub fabrykę daną / firmę z mocnym hasłem”).

Scena = RZECZ z transkryptu (tools/reel_cover_scene.sh, Codex image_gen, bez ludzi i tekstu). Ten skrypt kładzie hasło
w polach (opcjonalnie przekreślone czerwoną linią), pigułkę branży, odznakę narzędzia i MNIEJSZĄ twarz MK.
Kolory tylko z marki poza zielenią (pamięć vaulta okladki-paleta-poza-zielenia-i-hasla-ze-zrodla).

  python3.13 tools/reel_cover.py spec.json

spec: {"scene": "build/covers-v3/kody.png", "out": "build/covers-v3/kody-cover.png", "palette": "grafit" | "papier",
       "lines": ["KILKA DNI", "15 MINUT"], "strike": [0], "sub": "etykiety do całego zamówienia",
       "label": "PRODUKCJA · WYSYŁKA", "badges": ["Open Mercato"], "scene_shift": 0,
       "person": {"cut": "cut-denim.png", "height": 700, "cx": 790}}   # person opcjonalnie
Strefy Reels: treść między y 230 a 1660, prawa kolumna UI od y≈1100 (x > 950).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
CUTS = Path.home() / "Youtube Projects" / "_miniatury"
FONT_BOLD = str(CUTS / "PlusJakartaSans-800.ttf")
FONT_MEDIUM = str(CUTS / "PlusJakartaSans-500.ttf")
INK, PAPER, RED, AMBER, LIME = (17, 28, 24), (247, 246, 241), (215, 38, 61), (245, 166, 35), (180, 243, 114)
PALETTES = {
    "grafit": {"fields": [((255, 255, 255), INK), (AMBER, INK)], "label": (AMBER, INK), "sub": (255, 255, 255),
               "shade": (17, 28, 24)},
    "papier": {"fields": [(INK, PAPER), (LIME, INK)], "label": (AMBER, INK), "sub": INK, "shade": (247, 246, 241)},
}
LOGOS = {"Open Mercato": "open-mercato.png", "Excel": "excel.png", "Claude Code": "claude.png"}
TEXT_TOP, MARGIN, TEXT_MAX_W = 250, 64, 952


def cover_scene(path, shift):
    scene = Image.open(path).convert("RGB")
    scale = H / scene.height
    scene = scene.resize((round(scene.width * scale), H), Image.LANCZOS)
    left = max(0, min(scene.width - W, (scene.width - W) // 2 + shift))
    return scene.crop((left, 0, left + W, H))


def shade_top(img, color, height=900):
    """Gradient pod hasłem: czytelność bez zasłaniania rzeczy w środku kadru."""
    mask = Image.linear_gradient("L").resize((W, height)).transpose(Image.FLIP_TOP_BOTTOM).point(lambda v: int(v * .82))
    layer = Image.new("RGB", (W, height), color)
    img.paste(layer, (0, 0), mask)


def fit_font(text, size, max_w):
    while size > 60:
        font = ImageFont.truetype(FONT_BOLD, size)
        if font.getlength(text) + 56 <= max_w:
            return font
        size -= 4
    return ImageFont.truetype(FONT_BOLD, size)


def draw_fields(img, lines, strike, palette, top):
    draw = ImageDraw.Draw(img)
    y = top
    for i, line in enumerate(lines):
        bg, fg = PALETTES[palette]["fields"][min(i, 1)]
        font = fit_font(line, 150 if i else 128, TEXT_MAX_W)
        x0, y0, x1, y1 = draw.textbbox((0, 0), line, font=font)
        box_w, box_h = x1 - x0 + 56, y1 - y0 + 44
        draw.rounded_rectangle((MARGIN, y, MARGIN + box_w, y + box_h), radius=22, fill=bg)
        draw.text((MARGIN + 28 - x0, y + 22 - y0), line, font=font, fill=fg)
        if i in strike:   # duże przekreślenie: czerwona belka przez całe pole, lekko pod kątem
            bar = Image.new("RGBA", (box_w + 60, 30), RED + (255,)).rotate(-7, expand=True)
            img.paste(bar, (MARGIN - 30, y + box_h // 2 - bar.height // 2), bar)
        y += box_h + 22
    return y


def draw_pill(img, text, palette, y):
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_BOLD, 40)
    bg, fg = PALETTES[palette]["label"]
    width = font.getlength(text) + 52
    draw.rounded_rectangle((MARGIN, y, MARGIN + width, y + 70), radius=35, fill=bg)
    draw.text((MARGIN + 26, y + 14), text, font=font, fill=fg)
    return y + 70


def draw_sub(img, text, palette, y):
    font = ImageFont.truetype(FONT_MEDIUM, 50)
    plate = Image.new("RGBA", (round(font.getlength(text)) + 40, 72), PALETTES[palette]["shade"] + (215,))
    mask = Image.new("L", plate.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *plate.size), radius=18, fill=215)
    img.paste(plate, (MARGIN, y), mask)   # podkładka: podpis czytelny także na ruchliwej scenie (regały)
    ImageDraw.Draw(img).text((MARGIN + 20, y + 8), text, font=font, fill=PALETTES[palette]["sub"])
    return y + 80


def draw_badges(img, names, y):
    x = MARGIN
    for name in names:
        logo = Image.open(CUTS / "logo" / LOGOS[name]).convert("RGBA")
        logo.thumbnail((64, 64))
        plate = Image.new("RGBA", (logo.width + 28, logo.height + 28), (255, 255, 255, 235))
        mask = Image.new("L", plate.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, *plate.size), radius=20, fill=255)
        img.paste(plate, (x, y), mask)
        img.paste(logo, (x + 14, y + 14), logo)
        x += plate.width + 14


def paste_screen(img, screen):
    """Kawałek systemu z nagrania jako małe okno (MK 13.12: „może tylko kawałek systemu pokazać”): pasek okna, cień, lekki obrót."""
    shot = Image.open(screen["img"]).convert("RGB").crop(tuple(screen["crop"]))
    width = screen.get("w", 620)
    shot = shot.resize((width, round(shot.height * width / shot.width)), Image.LANCZOS)
    bar = 46
    win = Image.new("RGBA", (width, shot.height + bar), (255, 255, 255, 255))
    draw = ImageDraw.Draw(win)
    draw.rectangle((0, 0, width, bar), fill=(236, 238, 236))
    for k, color in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        draw.ellipse((18 + k * 26, 16, 32 + k * 26, 30), fill=color)
    if screen.get("title"):
        draw.text((110, 10), screen["title"], font=ImageFont.truetype(FONT_BOLD, 24), fill=INK)
    win.paste(shot, (0, bar))
    mask = Image.new("L", win.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *win.size), radius=18, fill=255)
    win.putalpha(mask)
    win = win.rotate(screen.get("rot", -3), expand=True, resample=Image.BICUBIC)
    shadow = Image.new("RGBA", win.size, (0, 0, 0, 0))
    shadow.putalpha(win.getchannel("A").filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .6)))
    img.paste(shadow, (screen["x"] + 10, screen["y"] + 22), shadow)
    img.paste(win, (screen["x"], screen["y"]), win)


def paste_film_band(img, band):
    """Kadr ze sceny nagrania (MK 13.12: portret w ramce „wygląda jak zdjęcie z dowodu”): szeroki kadr z gestem i studiem
    w prawym dolnym rogu, górna i lewa krawędź wtopione w scenę — czyta się jak ujęcie z filmu, a rzecz zostaje widoczna."""
    frame = Image.open(band["img"]).convert("RGB")
    width = band.get("w", W)
    frame = frame.resize((width, round(frame.height * width / frame.width)), Image.LANCZOS)
    x, y = W - width, band.get("y", H - frame.height)
    fade_top, fade_left = band.get("fade", 220), band.get("fade_left", 0 if width == W else 200)
    top_ramp = Image.new("L", frame.size, 255)
    top_ramp.paste(Image.linear_gradient("L").resize((frame.width, fade_top)), (0, 0))
    left_ramp = Image.new("L", frame.size, 255)
    if fade_left:
        left_ramp.paste(Image.linear_gradient("L").rotate(90, expand=True).resize((fade_left, frame.height)), (0, 0))
    mask = ImageChops.darker(top_ramp, left_ramp)
    img.paste(frame, (x, y), mask)


def paste_film(img, film):
    """MK jako kawałek nagrania (MK 13.12: „pokazanie mnie jako kawałek nagrania (scena) z filmu”) zamiast wycinka:
    kadr z kamery rolki w ramce akcentu, z paskiem odtwarzania, żeby czytało się jako fragment filmu."""
    frame = Image.open(film["img"]).convert("RGB")
    width = film.get("w", 420)
    frame = frame.resize((width, round(frame.height * width / frame.width)), Image.LANCZOS)
    pad = 8
    card = Image.new("RGBA", (width + 2 * pad, frame.height + 2 * pad), AMBER + (255,))
    card.paste(frame, (pad, pad))
    draw = ImageDraw.Draw(card)
    y_bar = card.height - pad - 26
    draw.rectangle((pad + 22, y_bar, card.width - pad - 22, y_bar + 8), fill=(255, 255, 255, 120))
    draw.rectangle((pad + 22, y_bar, pad + 22 + int((width - 44) * film.get("progress", .32)), y_bar + 8), fill=RED + (255,))
    draw.ellipse((pad + 22 + int((width - 44) * film.get("progress", .32)) - 11, y_bar - 7, pad + 33 + int((width - 44) * film.get("progress", .32)), y_bar + 15), fill=(255, 255, 255))
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *card.size), radius=28, fill=255)
    card.putalpha(mask)
    card = card.rotate(film.get("rot", 3), expand=True, resample=Image.BICUBIC)
    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    shadow.putalpha(card.getchannel("A").filter(ImageFilter.GaussianBlur(24)).point(lambda v: int(v * .65)))
    img.paste(shadow, (film["x"] + 8, film["y"] + 20), shadow)
    img.paste(card, (film["x"], film["y"]), card)


def paste_person(img, person):
    cut = Image.open(CUTS / person["cut"]).convert("RGBA")
    height = person.get("height", 700)
    cut = cut.resize((round(cut.width * height / cut.height), height), Image.LANCZOS)
    x, y = person.get("cx", 790) - cut.width // 2, H - height
    glow = Image.new("RGBA", cut.size, (0, 0, 0, 0))
    glow.putalpha(cut.getchannel("A").filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * .55)))
    img.paste(glow, (x, y - 10), glow)
    img.paste(cut, (x, y), cut)


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    palette = spec.get("palette", "grafit")
    img = cover_scene(spec["scene"], spec.get("scene_shift", 0))
    shade_top(img, PALETTES[palette]["shade"])
    y = spec.get("text_top", TEXT_TOP)   # 14.12: zajawka 4:5 ma panel ~800 px, hasło wyżej
    if spec.get("label"):
        y = draw_pill(img, spec["label"], palette, y) + 26
    y = draw_fields(img, spec["lines"], set(spec.get("strike", [])), palette, y)
    if spec.get("sub"):
        y = draw_sub(img, spec["sub"], palette, y + 4)
    if spec.get("badges"):
        draw_badges(img, spec["badges"], y + 12)
    if spec.get("film_band"):
        paste_film_band(img, spec["film_band"])
    if spec.get("screen"):
        paste_screen(img, spec["screen"])
    if spec.get("film"):
        paste_film(img, spec["film"])
    if spec.get("person"):
        paste_person(img, spec["person"])
    if spec.get("panel_h"):
        # MK 13.12: klatka 0 dzielona jak rolka — u góry zdjęcie okładki, na dole MK z nagrania
        panel_h = spec["panel_h"]
        img = img.crop((0, 0, W, panel_h))
        ImageDraw.Draw(img).rectangle((0, panel_h - 6, W, panel_h), fill=PALETTES[palette]["fields"][1][0])
        img.save(spec["out"], quality=92)
        print("✓", spec["out"])
        bottom = spec.get("bottom")
        if bottom:
            frame = Image.open(bottom["frame"]).convert("RGB")
            src_y = bottom.get("src_y", panel_h)
            full_h = spec.get("full_h", H)   # 1350 dla 4:5
            full = Image.new("RGB", (W, full_h))
            full.paste(frame.crop((0, src_y, W, src_y + full_h - panel_h)), (0, panel_h))
            full.paste(img.convert("RGB"), (0, 0))
            full.save(bottom["out"], quality=92)
            print("✓", bottom["out"])
        return
    img.save(spec["out"], quality=92)
    print("✓", spec["out"])


if __name__ == "__main__":
    main()
