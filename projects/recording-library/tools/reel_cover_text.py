"""tools/reel_cover_text.py — okładka rolki v6 = obraz v5 (Higgsfield, 14.12) + hasło złożone od nowa w polu bezpiecznym.
Pole (kadr 1080×1920): x 130–950 (prawa kolumna 130 px wolna), dół ≤ 1640 (strefa zakazana od 1660), linie 2–3.
Krój zmniejszany, nigdy nie skracamy pytania."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ANTON = str(Path.home() / "Library/Fonts/flowbiz-cover/Anton-Regular.ttf")
JAKARTA = str(Path.home() / "Youtube Projects/_miniatury/PlusJakartaSans-800.ttf")
WHITE, MINT, AMBER, INK, RED = (255, 255, 255), (52, 230, 150), (245, 166, 35), (17, 28, 24), (226, 38, 52)
REF_W = 1080

def run(spec, src_dir, out_dir):
    im = Image.open(src_dir / spec["src"]).convert("RGB")
    if im.height / im.width > 1.5:              # źródło Higgsfield 1520×2688 ≠ 9:16 → przytnij boki, nie rozciągaj
        w = round(im.height * 9 / 16); x = (im.width - w) // 2
        im = im.crop((x, 0, x + w, im.height))
    W, H = im.size; s = W / REF_W
    x0, x1 = 130 * s, 950 * s
    bottom = spec.get("bottom", 1640 if H / W > 1.5 else 1250) * s * (1 if H / W > 1.5 else 1)
    min_top = spec["min_top"] * H
    lines = spec["lines"]                      # [[["SŁOWO ", "w"|"m"|"s"], ...], ...]  w=białe m=mięta s=przekreślone
    label_h, label_gap = 104 * s / 1.4074 * 1.0, 22 * s
    pill = spec.get("pill")                    # dodatkowa bursztynowa plakietka nad hasłem (o14-b3)
    # dopasuj krój: najwięcej, co się mieści w szerokości i wysokości
    size = spec.get("max", 128) * s
    while True:
        f = ImageFont.truetype(ANTON, int(size)); lh = size * 1.22
        widths = [sum(f.getlength(t) for t, _ in ln) for ln in lines]
        pill_h = (size * 0.55 + 6 * s) if pill else 0
        ext = [(min(f.getbbox(t)[1] for t, _ in ln), max(f.getbbox(t)[3] for t, _ in ln)) for ln in lines]
        line_gap = 18 * s
        text_h = sum(b - a for a, b in ext) + line_gap * (len(lines) - 1)
        block = label_h + label_gap + pill_h + (label_gap if pill else 0) + text_h
        if max(widths) <= (x1 - x0) - 4 * s and bottom - block >= min_top or size < 60 * s:
            break
        size -= 2
    top = bottom - block
    # tło: gradient z krawędzi kadru (kolor wiersza z lewego i prawego brzegu), łagodne wejście 160 px
    arr = np.asarray(im).astype(np.float32)
    edge = np.concatenate([arr[:, 6:40], arr[:, W - 40:W - 6]], axis=1).mean(axis=1)
    k = 61; edge = np.array([edge[max(0, i - k):i + k].mean(axis=0) for i in range(H)])
    erase_from = int(min(top, spec["old_top"] * H) - 40 * s)
    fade = int(160 * s)
    for y in range(max(0, erase_from - fade), H):
        a = 1.0 if y >= erase_from else (y - (erase_from - fade)) / fade
        a = a * a * (3 - 2 * a)
        arr[y] = arr[y] * (1 - a) + edge[y] * a
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cx = (x0 + x1) / 2
    # etykieta serii + branża
    lf = ImageFont.truetype(JAKARTA, int(58 * s / 1.4074 * 1.0 * 1.0))
    parts = [("AI W PRAKTYCE", AMBER, INK)] + ([(spec["branch"], INK, WHITE)] if spec.get("branch") else [])
    pad = 30 * s / 1.4074
    pw = [d.textlength(t, font=lf) + 2 * pad for t, *_ in parts]
    x = cx - sum(pw) / 2; y = top
    for (t, bg, fg), w in zip(parts, pw):
        d.rounded_rectangle([x, y, x + w, y + label_h], radius=18 * s / 1.4074, fill=bg, outline=(bg if bg != INK else (60, 80, 70)), width=2)
        d.text((x + w / 2, y + label_h / 2 + 2), t, font=lf, fill=fg, anchor="mm"); x += w
    y = top + label_h + label_gap
    if pill:
        pf = ImageFont.truetype(JAKARTA, int(size * 0.40)); ph = size * 0.55 + 6 * s
        w = d.textlength(pill, font=pf) + 2 * pad
        d.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + ph], radius=14 * s / 1.4074, fill=AMBER)
        d.text((cx, y + ph / 2 + 2), pill, font=pf, fill=INK, anchor="mm"); y += ph + label_gap
    # hasło z cieniem
    shadow = Image.new("L", im.size, 0); sd = ImageDraw.Draw(shadow)
    rows = []
    for ln, w, (a, b) in zip(lines, widths, ext):
        x = cx - w / 2; row = []; y0 = y - a          # górna krawędź glifów linii = y
        for t, c in ln:
            row.append((x, y0, t, c)); x += f.getlength(t)
        rows.append(row); y += (b - a) + line_gap
    for row in rows:
        for x, y, t, c in row: sd.text((x, y), t, font=f, fill=200)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10 * s / 1.4074))
    im.paste(Image.new("RGB", im.size, (5, 15, 11)), (0, 0), shadow)
    d = ImageDraw.Draw(im)
    right = 0
    for row in rows:
        for x, y, t, c in row:
            d.text((x, y), t, font=f, fill=MINT if c == "m" else WHITE)
            bb = d.textbbox((x, y), t.rstrip(), font=f); right = max(right, bb[2])
            if c == "s":
                my = (bb[1] + bb[3]) / 2
                d.line([bb[0] - 6 * s, my + 8 * s, bb[2] + 6 * s, my - 8 * s], fill=RED, width=int(14 * s / 1.4074))
    gaps = []
    for a, b in zip(rows, rows[1:]):
        low = max(d.textbbox((x, y), t, font=f)[3] for x, y, t, c in a)
        high = min(d.textbbox((x, y), t, font=f)[1] for x, y, t, c in b)
        gaps.append(round((high - low) / s))
    last = rows[-1][0]; lb = d.textbbox((last[0], last[1]), "Ą", font=f)
    out = out_dir / spec["out"]
    im.save(out.with_suffix(".png"))
    # 9:16 → dokładnie 1080×1920 (cto 16.12: było 1080×1910)
    ref = im.resize((REF_W, round(H * REF_W / W)), Image.LANCZOS); ref.save(out.with_suffix(".jpg"), quality=90)
    text_bottom = max(d.textbbox((x, y), t, font=f)[3] for x, y, t, c in rows[-1]) / s
    return {"out": out.name, "font_px_1080": round(size / s), "text_right_1080": round(right / s), "text_bottom_1080": round(text_bottom),
            "top_1080": round(top / s), "min_line_gap_1080": min(gaps) if gaps else None}

if __name__ == "__main__":
    specs = json.load(open(sys.argv[1])); src = Path(sys.argv[2]); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    for sp in specs: print(json.dumps(run(sp, src, out), ensure_ascii=False))

# Użycie (16.12, decyzja cmo do wzoru v5, A7 weryfikatora):
#   python3.13 tools/reel_cover_text.py packaging/covers/v6/spec.json ~/tailnet-pliki/okladki-kontekst-2026-12-14 <out>
# Linie stoją według faktycznego obrysu liter z odstępem 18 px (ogonki Ę/Ą nie wchodzą w linię niżej — cto 16.12).
# Hasła tylko ze słów z rolki (A3: tools/cover_verify.py card <id> --transcript <whisper rolki>.json).
# ad-14: zdjęcie hali bez ludzi (C3) w ~/tailnet-pliki/okladki-v6-2026-12-16/. Krój Anton (OFL) w ~/Library/Fonts/flowbiz-cover/.
# Klatka 0 rolki --anim = cover_image w storyboardzie: nowa okładka wymaga renderu rolki (A5).
