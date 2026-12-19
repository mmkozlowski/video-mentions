#!/usr/bin/env python3
"""Opakowanie klipu w grafikę: storyboard → kompozycja HyperFrames → MP4.

Jeden storyboard (packaging/storyboards/<clip>.json) daje wszystkie warianty:

  format   reels    9:16, twarz u góry, karty w dolnym panelu, napisy, CTA organiczne
           ad       9:16, jak reels + hook na starcie, stały chip CTA, plansza końcowa
           youtube  16:9, twarz pełnym kadrem, karty w panelu bocznym, bez napisów
  palette  A        kanał YouTube — #0A0A08 + bursztyn, DM Sans
           B        strona flowbiz.pl — ciemna zieleń + #1C9E7A, Plus Jakarta Sans

Zdarzenia w storyboardzie kotwiczą się na SŁOWACH (`"at": "lotnisku"`), nie na
sekundach — po przecięciu klipu grafika jedzie razem z wypowiedzią. Liczba
w `at` to sekundy osi klipu, "+1.5" to przesunięcie od poprzedniego zdarzenia.

  python3 tools/package.py ad-19-ra1                      # wszystkie formaty × palety
  python3 tools/package.py ad-19-ra1 --format reels --palette A
  python3 tools/package.py ad-19-ra1 --render             # + render MP4 do final/samples/
  python3 tools/package.py ad-19-ra1 --snapshot 3 12      # klatki kontrolne
"""
import argparse
import base64
import html
import json
import sys
import os
import random
import re
import shutil
import subprocess
from pathlib import Path

from sources import load_clips, BUILD, DATA, FACE_CENTER_X, LIBRARY, PROJECT, SOURCE_W
from media_link import stable_path


def media_source(src):
    """Plik mediów ze storyboardu: z worktree, a gdy go tam nie ma (worktree bez symlinków media_link) — ze wspólnego
    folderu (17.12: b-roll h01–h18 leżał tylko w usuniętym worktree cerith)."""
    local = PROJECT / src
    return local.resolve() if local.exists() else stable_path(src)

PACK = PROJECT / "packaging"
BRAND = PACK / "brand"
OUT = BUILD / "packaging"
FINAL = PROJECT / "final" / "samples"
GSAP = Path.home() / ".claude/skills/talking-head-recut/assets/vendor/gsap.min.js"
NODE22 = Path.home() / ".nvm/versions/node/v22.22.2/bin"
FPS = 30
# Tempo mowy w formatach krótkich (rolka, reklama, zajawka 4:5) — Mateusz 12.10: noc z kolorem
# i tempem, wybrane 1,05× (rekomendacja: żwawiej, ale bez „wiewiórki”; wysokość głosu zostaje).
# Odcinki 16:9 zostają 1,00× — ich rozdziały siedzą w opisach YouTube w studiu jako sekundy.
# Storyboard „tempo” nadpisuje. Kotwice słowne przesuwają się same, liczby w storyboardzie
# (sekundy osi klipu) przelicza Clock.at, czasy względne „+3” zostają czasem ekranowym.
TEMPO_SHORT = 1.05
# Etykieta serii na każdej planszy (Mateusz 13.10: „label AI w praktyce w firmie — żeby od razu
# było skojarzenie z AI”). Obramowana pigułka nad nadtytułem — celowo inna niż znak treści
# wygenerowanej („AI · Ujęcie wygenerowane przez AI”), żeby seria nie udawała oznaczenia AI Act.
SERIES_TAG = "<b>AI</b> w praktyce · w firmie"


def tempo_for(board, fmt):
    return float(board.get("tempo", 1.0 if fmt == "youtube" else TEMPO_SHORT))

PALETTES = {
    # Kanał YouTube — ta sama paleta co system wstawek (scene-shell.css).
    "A": dict(name="kanał YouTube", bg="#0A0A08", panel="#0D0D0B", raised="#16140F",
              line="#2E2C28", text="#FAF8F0", muted="#9A938A", accent="#F5A623",
              accent2="#6BAA6B", danger="#C0553A", on_accent="#0A0A08",
              font="DM Sans", grid="rgba(245,166,35,0.06)", tag="#F5A623", tag_text="#FFFFFF",
              mono="DM Sans", kicker_color="#FAF8F0", box_bg="#F5A623", box_fg="#0A0A08", logo="flowbiz-ai.png"),
    # Strona flowbiz.pl — tryb ciemny strony (hsl 165 40% 8%) + marka #1C9E7A.
    "B": dict(name="strona flowbiz.pl", bg="#0C1D18", panel="#10241E", raised="#163029",
              line="#24413A", text="#F4FAF7", muted="#8FB0A6", accent="#1C9E7A",
              accent2="#F5A623", danger="#E5604A", on_accent="#FFFFFF",
              font="Plus Jakarta Sans", grid="rgba(28,158,122,0.08)", tag="#F5A623", tag_text="#FFFFFF",
              mono="Plus Jakarta Sans", kicker_color="#F4FAF7", box_bg="#1C9E7A", box_fg="#FFFFFF", logo="flowbiz-ai.png"),
    # AI Słupsk — tokeny ze strony aislupsk.pl (src/index.css): granat-fiolet, róż,
    # nagłówki pochyłe (Mateusz 9.10: „pod aislupsk idź w tym kierunku wizualnym”).
    "S": dict(name="AI Słupsk", bg="#160A2E", panel="#1A0D36", raised="#2C1F47",
              line="#392D53", text="#FFFFFF", muted="#ADA3C2", accent="#FF3388",
              accent2="#A219E6", danger="#FF5A5A", on_accent="#FFFFFF",
              font="Plus Jakarta Sans", grid="rgba(255,51,136,0.07)", tag="#FF3388", tag_text="#FFFFFF", mono="Plus Jakarta Sans", kicker_color="#FFFFFF",
              box_bg="#FF3388", box_fg="#FFFFFF", logo="flowbiz-ai.png", heading_style="italic", word_gap="0.1em",
              bg_fill="linear-gradient(135deg,#160A2E 0%,#0F173D 50%,#261745 100%)"),
    # Źródło prawdy: flowbiz-automation-unlocked/docs/brand/wideo-i-reklamy.md + brand.json — tu kopia do czasu odczytu z pliku.
    # Reklamy FlowBiz („forest”, flowbiz-ads-studio/tools/templates): prawie czarne zielone tło z siatką,
    # mięta jako akcent i przycisk z ciemnym tekstem, nadtytuły Space Mono w bursztynie, liczba na
    # białej karcie w ciemnej zieleni, logo w wersji forest. 13.10 — próba po odrzuceniu B.
    "F": dict(name="reklamy FlowBiz (forest)", accent_glow="rgba(47,211,160,.35)", bg="#071B15", panel="#09211A", raised="#0E2A22",
              line="#1F4A3E", text="#FFFFFF", muted="#A7B8B1", accent="#2FD3A0",
              accent2="#F4A72A", danger="#FFFFFF", on_accent="#0E1F1A",   # 13.10: pomarańczowe przekreślenie „nie pasuje”
              font="Plus Jakarta Sans", grid="rgba(47,211,160,0.06)", tag="#F4A72A", tag_text="#0E1F1A",
              mono="Space Mono", kicker_color="#F4A72A", box_bg="#FFFFFF", box_fg="#14795E",
              logo="flowbiz-ai-forest.svg",
              # okna systemu (makiety, Telegram, czat) jasne jak biała karta w reklamach — zielone
              # „zlewały się z tłem” (Mateusz 13.10, ch-vacu-1 zajawka)
              mockup=dict(panel="#FFFFFF", raised="#EEF4F1", line="#D3DED9", text="#0E1F1A", muted="#5E6E68",
                          accent="#14795E", accent2="#B86E00", danger="#C2410C", on_accent="#FFFFFF")),
}
for palette in PALETTES.values():
    palette.setdefault("heading_style", "normal")
    palette.setdefault("bg_fill", palette["bg"])
    palette.setdefault("word_gap", "normal")   # kursywa z ujemnym trackingiem zlepia słowa

# Mateusz 9.10: zostajemy przy A (bursztyn) — zieleń B wygląda kiepsko na wideo.
# B zostaje w słowniku do ręcznego --palette B, ale nie renderuje się domyślnie.
ACTIVE_PALETTES = ["F"]
# 13.10: zieleń ze strony (B) odrzucona („zieleń mi tu nie siedzi w ogóle”), zieleń jak w reklamach
# (F „forest”) wybrana po porównaniu z czernią (A) — wszystkie formaty, odcinki 16:9 też.
FORMAT_PALETTE = {"reels": "F", "ad": "F", "ad45": "F", "feed": "F", "youtube": "F"}

# Plansza końcowa rolki (Mateusz 13.10): zamiast „Napisz SŁOWO w komentarzu” (30 różnych słów,
# obiecane materiały, za którymi nic nie stało) — bezpłatna konsultacja online z przyciskiem
# i telefonem oraz zachęta do kanału YouTube. Zmieniasz tutaj, nie w storyboardach.
REELS_CTA = {
    "flowbiz": dict(kicker="Bezpłatna konsultacja online", title="Pokażę, jak to wygląda *u *Ciebie",
                    checks=["30 minut", "bezpłatnie", "jeden proces"],
                    youtube="Całe case study na kanale YouTube"),
    "aislupsk": dict(kicker="Warsztaty AI dla firm", title="Zapisz się na *najbliższe warsztaty"),
}


def output_name(clip, board):
    """Nazwa wyjścia: id klipu, a dla wariantu testu A/B id--wariant."""
    return clip["id"] + (f"--{board['variant']}" if board.get("variant") else "")


def board_brand(board, clip):
    return board.get("brand", clip["brand"])


def palettes_for(board, clip, fmt=None):
    """Marka ma swoją paletę (AI Słupsk → S); flowbiz — paleta formatu (FORMAT_PALETTE)."""
    brand = BRANDS[board.get("brand", clip["brand"])]
    if brand.get("palette"):
        return [brand["palette"]]
    return [FORMAT_PALETTE[fmt]] if fmt else ACTIVE_PALETTES

# Kolor marki w wersji czytelnej na ciemnym tle (jak w projects/youtube).
LOGO_COLORS = {
    "claude": "#D97757", "anthropic": "#D97757", "openmercato": "#F5A623", "github": "#FAF8F0",
    "hubspot": "#FF7A59", "salesforce": "#00A1E0", "n8n": "#EA4B71", "make": "#B36BFF",
    "zapier": "#FF4F00", "openai": "#FAF8F0", "excel": "#21A366", "googlesheets": "#34A853",
    "googledrive": "#4285F4", "shopify": "#7AB55C", "woocommerce": "#C285D6", "slack": "#FAF8F0",
    "notion": "#FAF8F0", "airtable": "#18BFFF", "retool": "#5B8AF5", "gmail": "#EA4335",
    "youtube": "#FF0000", "wordpress": "#5A9FC4", "telegram": "#26A5E4", "whatsapp": "#25D366", "obsidian": "#A88BFA",
    "googlegemini": "#8E9BFF", "allegro": "#FF5A00", "adobeacrobatreader": "#EC1C24",
    "googlecalendar": "#4285F4", "dropbox": "#0061FF",
    # ep-marpasz (noc 04.11): znaki z oficjalnych stron, obrysowane potrace — kolory czytelne na #0A0A08
    "apilo": "#8B7CF6", "baselinker": "#4D8DFF", "inpost": "#FFCC05", "nexo": "#3FC1E6", "erli": "#2BB3C0",
}

BRANDS = {
    "flowbiz": dict(mark="flowbiz", tagline="systemy AI-first dla firm", web="flowbiz.pl",
                    phone="536 507 701", places=["Słupsk", "Pomorze", "Gdańsk", "Koszalin"]),
    "aislupsk": dict(mark="AI Słupsk", tagline="warsztaty AI dla firm z regionu", web="aislupsk.pl",
                     phone="536 507 701", places=["Słupsk", "Lębork", "Ustka", "Koszalin"],
                     palette="S", cutout="mateusz-cutout.png"),
}

FORMATS = {
    "reels": dict(w=1080, h=1920, face_h=1215),
    # reklama 9:16 do Rolek/Relacji Meta (26.10): dolne ~35% zasłania karta „Dowiedz się więcej”,
    # nazwa konta i opis, górne ~14% pasek — panel z kartami zaczyna się wyżej (860 zamiast 1215)
    "ad": dict(w=1080, h=1920, face_h=860),
    "youtube": dict(w=1920, h=1080, face_h=1080),
    # zajawka odcinka na LinkedIn / Facebook: pion 4:5 zajmuje feed, a nie jest ucinany jak 9:16
    "feed": dict(w=1080, h=1350, face_h=810),
    # reklama do feedu Meta: geometria 4:5 jak `feed`, zachowanie jak `ad` (plansza konsultacji, znaczek CTA)
    "ad45": dict(w=1080, h=1350, face_h=810),
}
AD_FORMATS = ("ad", "ad45")


# ── czas: kotwice na słowach ─────────────────────────────────────────────────

def norm(text):
    return re.sub(r"[^\wąćęłńóśźż0-9%]", "", text.lower())


class Clock:
    @staticmethod
    def match(word, target):
        """Dokładne słowo; prefiks tylko z tyldą („zapam~”) — „Po” nie może trafić w „początku”."""
        text, prefix = target
        return norm(word).startswith(text) if prefix else norm(word) == text

    def __init__(self, words, fixes, tempo=1.0):
        self.words = words
        self.fixes = fixes
        self.tempo = tempo
        self.cursor = 0.0

    def at(self, value, base=None, floor=None):
        """'słowo' | 'słowo#2' | 12.3 | '+1.5' → sekundy osi klipu.

        Słowo szukane jest od `floor` w przód (domyślnie od bieżącego zdarzenia) —
        inaczej „Siedzi” trafia w pierwsze „siedzi” z hooka i czas wychodzi ujemny."""
        floor = self.cursor if floor is None else floor
        if isinstance(value, (int, float)):
            return float(value) / self.tempo
        if value.startswith("+"):
            return (base if base is not None else self.cursor) + float(value[1:])
        phrase, _, nth = value.partition("#")
        target = [(norm(p), p.endswith("~")) for p in phrase.split() if norm(p)]
        if not target:  # 19.12: „· *da się…” — sam znak interpunkcyjny nie jest słowem (wcześniej IndexError)
            raise SystemExit(f"nie ma słowa „{value}” w klipie")
        hits = []
        for i in range(len(self.words) - len(target) + 1):
            if all(self.match(self.words[i + k]["word"], target[k]) for k in range(len(target))):
                hits.append(self.words[i]["start"])
        hits = [h for h in hits if h >= floor - 0.01]
        if not hits:
            raise SystemExit(f"nie ma słowa „{value}” w klipie")
        return hits[int(nth or 1) - 1]


# ── zasoby ───────────────────────────────────────────────────────────────────

def logos_css():
    rows = [".logo{display:inline-block;flex:none;height:1em;background-color:currentColor;"
            "-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;-webkit-mask-position:center;"
            "mask-position:center;-webkit-mask-size:contain;mask-size:contain}"]
    for svg in sorted((BRAND / "logos").glob("*.svg")):
        text = svg.read_text()
        box = re.search(r'viewBox="\s*[\d.-]+\s+[\d.-]+\s+([\d.]+)\s+([\d.]+)', text)
        ratio = float(box.group(1)) / float(box.group(2)) if box else 1.0
        data = base64.b64encode(text.encode()).decode()
        color = LOGO_COLORS.get(svg.stem, "#FAF8F0")
        rows.append(f".logo-{svg.stem}{{width:{ratio:.3f}em;color:{color};"
                    f"-webkit-mask-image:url(data:image/svg+xml;base64,{data});"
                    f"mask-image:url(data:image/svg+xml;base64,{data})}}")
    return "\n".join(rows)


def logo_ratio(name):
    box = re.search(r'viewBox="\s*[\d.-]+\s+[\d.-]+\s+([\d.]+)\s+([\d.]+)', (BRAND / "logos" / f"{name}.svg").read_text())
    return float(box.group(1)) / float(box.group(2)) if box else 1.0


def logo_in_tile(name, size, tile_w):
    """Szeroki znak słowny (Open Mercato) nie może wyjść poza kafelek — liczymy wysokość z proporcji."""
    return logo(name, int(min(size, tile_w / logo_ratio(name))))


def logo(name, size=None, color=None):
    style = []
    if size:
        style.append(f"font-size:{size}px")
    if color:
        style.append(f"color:{color}")
    return f'<i class="logo logo-{name}" style="{";".join(style)}"></i>'


# Wejścia plansz na cały ekran: (from, to, czas). Kolejność cyklu = różne kierunki obok siebie.
ENTER_FX = {
    "wipe": ('{clipPath:"inset(0% 100% 0% 0%)"}', '{clipPath:"inset(0% 0% 0% 0%)"}', 0.5),
    "iris": ('{clipPath:"circle(0% at 50% 50%)"}', '{clipPath:"circle(75% at 50% 50%)"}', 0.55),
    "push": ('{xPercent:100}', '{xPercent:0}', 0.5),
    "rise": ('{yPercent:100}', '{yPercent:0}', 0.5),
    "zoom": ('{scale:1.35,opacity:0}', '{scale:1,opacity:1}', 0.45),
    "blinds": ('{clipPath:"inset(50% 0% 50% 0%)"}', '{clipPath:"inset(0% 0% 0% 0%)"}', 0.45),
}
ENTER_CYCLE = ["wipe", "push", "iris", "rise", "zoom", "blinds"]
# Katalog przejść 12.12 (brief 3 cmo, vault marketing/plans/2026-12-12-plan-higgsfield.md): wejścia
# z ruchem marki zamiast samego przenikania. Proste z/do jak wyżej + trzy z dodatkową warstwą
# (ENTER_LAYERED: belka, pasy, cyfrowe przesunięcie). Poza cyklem auto — tylko jawnie: `"enter": "swipe"`.
# Podgląd każdego: final/catalog/transitions/ (KATALOG-UKLADOW, sekcja „Przejścia”).
ENTER_FX.update({
    "doors": ('{clipPath:"inset(0% 50% 0% 50%)"}', '{clipPath:"inset(0% 0% 0% 0%)"}', 0.55),
    "diagonal": ('{clipPath:"polygon(0% 0%,0% 0%,-40% 100%,-40% 100%)"}', '{clipPath:"polygon(0% 0%,140% 0%,100% 100%,-40% 100%)"}', 0.6),
    "blur-zoom": ('{scale:1.5,opacity:0,filter:"blur(28px)"}', '{scale:1,opacity:1,filter:"blur(0px)"}', 0.55),
})
ENTER_LAYERED = ("swipe", "bars", "glitch")
# Odcinki 16:9 (MK 13.12: „fajne te przejścia i dźwięki — opcje do wdrożenia do odcinków”): storyboard odcinka
# z `"enters": "auto"` dostaje cykl z katalogu na planszach bez własnego `enter`. Bez pola — jak dotąd
# (przenikanie + błysk), żeby gotowe odcinki renderowały się 1:1. `glitch` i `count` tylko jawnie.
ENTER_CYCLE_EPISODE = ["swipe", "doors", "bars", "diagonal", "blur-zoom"]
# 17.12 MK (item 59): „mogą być, ale tylko przy ewidentnym cięciu, a nie co chwilę”. Błysk = biały błysk planszy,
# belka `swipe` i pas światła `whip` (motion_samples). Wolno go tylko na wyraźnym cięciu (wejście/wyjście planszy,
# b-roll na pełny ekran, skok sceny), nie częściej niż co FLASH_MIN_GAP s i najwyżej FLASH_MAX_REEL razy w rolce
# (odcinek 16:9: sam odstęp). Storyboard: `"flash": false` = bez błysków, `"flash": true` = bez odstępu i limitu.
FLASH_MIN_GAP = 8.0
FLASH_MAX_REEL = 3


def flash_times(candidates, taken=(), mode=None, limit=FLASH_MAX_REEL, min_gap=FLASH_MIN_GAP):
    """Które z kandydatów na błysk zostają: po kolei w czasie, z odstępem od już przyjętych (`taken`, np. błyski
    bazy pod warstwą --anim) i limitem łącznym. `mode` = pole `"flash"` storyboardu."""
    if mode is False:
        return []
    if mode is True:
        return sorted(candidates)
    kept, used = [], list(taken)
    for t in sorted(candidates):
        if limit is not None and len(used) >= limit:
            break
        if all(abs(t - u) >= min_gap for u in used):
            kept.append(t)
            used.append(t)
    return kept


# Tła 3D na plansze/łączniki (Higgsfield GPT Image, kolory forest; 1 kr za sztukę) — `"bg": "<nazwa>"`.
BG3D = PROJECT / "assets" / "higgsfield"


DIGIT_GROUP = re.compile(r"^\*?\+?\d[\d\u00a0]*%?$")


def tokens(text):
    """Słowa do złamania w linii — ciąg grup cyfr (numer telefonu „536 507 701”) i liczba
    z jednostką („3 miesiące”) to jeden token: nie rozjeżdżają się na dwie linie, a akcent
    z gwiazdki obejmuje całość."""
    out = []
    for word in text.split():
        if out and (word == "→" or out[-1].endswith("→")):
            # „70% → 94%” to jedna para — strzałka nie zaczyna ani nie kończy linii
            out[-1] += "\u00a0" + word.lstrip("*")
        elif out and DIGIT_GROUP.match(out[-1]) and (DIGIT_GROUP.match(word) or (word[:1].isalpha() and "\u00a0" not in out[-1])):
            # „3 miesiące”, „15 minut” — liczba nie zostaje sama na końcu linii
            out[-1] += "\u00a0" + word.lstrip("*")
        else:
            out.append(word)
    return out


def sentences(text):
    return [p for p in re.split(r"(?<=[.?!])\s+", text.strip()) if p]


def fit(text, width, largest, lines=1, smallest=34):
    """Rozmiar fontu, przy którym tekst mieści się w strefie: najdłuższe słowo w jednej
    linii i całość w `lines` liniach. Szacunek z szerokości znaku (0,68 em dla DM Sans 800),
    bo w kompozycji nie ma pomiaru przed renderem — sprawdza to potem hyperframes check."""
    clean = text.replace("*", "")
    longest = max((len(w) for w in tokens(clean)), default=1)
    size = min(largest, width / (0.68 * longest), width * lines / (0.64 * max(len(clean), 1)))
    return max(smallest, int(size))


def fit_tight(text, width, largest, lines=1, smallest=60):
    """Jak fit(), ale z szerokością znaku zmierzoną na klatkach Plus Jakarta 900 (13.12: ~0,49 em w „Na początku trzy?”, szerokie o/n/m do ~0,6 em — „Ponad normę” łamało się przy 0,52) —
    fit() z 0,64–0,68 em zostawiał nowe plansze tekstowe na ~70% szerokości kadru."""
    clean = text.replace("*", "")
    longest = max((len(w) for w in tokens(clean)), default=1)
    size = min(largest, width / (0.56 * longest), width * lines / (0.6 * max(len(clean), 1)))
    return max(smallest, int(size))


def glue_short_words(markup):
    """„z”, „w”, „u” nie zostają same na końcu linii — sklejone z następnym słowem albo ramką."""
    return re.sub(r'(<span class="w(?: acc)?">[wWzZiIoOaAuU]</span>) (<span class="(?:w|pbox)[^"]*">[^<]*</span>)',
                  r'<span class="nb">\1&nbsp;\2</span>', markup)


def esc(text):
    return html.escape(text, quote=True)


# ── budowa kompozycji ────────────────────────────────────────────────────────

class Composition:
    def __init__(self, clip, board, fmt, palette):
        self.clip, self.board, self.fmt, self.pal = clip, board, fmt, PALETTES[palette]
        self.palette_key = palette
        self.mock_pal = {**self.pal, **self.pal.get("mockup", {})}
        self.geo = FORMATS[fmt]
        self.vertical = fmt != "youtube"
        self.brand = BRANDS[board.get("brand", clip["brand"])]
        self.tempo = tempo_for(board, fmt)
        recipe_file = LIBRARY / clip["id"] / "recipe.json"
        if recipe_file.exists() and json.load(open(recipe_file))["ranges"] != clip["ranges"]:
            # 22.11: edl zmienione, master nie — render brał długość z nowych zakresów, a obraz ze starego cięcia
            # (zostało zająknięcie, a końcówka „działa” ucięta)
            raise SystemExit(f"{clip['id']}: master nieaktualny względem edl — najpierw python3 tools/cut.py {clip['id']}")
        words = json.load(open(LIBRARY / clip["id"] / "words.json"))
        self.splices_file = LIBRARY / clip["id"] / "splices.json"
        fixes = json.load(open(DATA / "caption-fixes.json"))
        self.words = [dict(w, word=self.fix(w["word"], fixes, words[i - 1]["word"] if i else ""),
                           start=round(w["start"] / self.tempo, 3), end=round(w["end"] / self.tempo, 3))
                      for i, w in enumerate(words)]
        self.clock = Clock(self.words, fixes, self.tempo)
        self.clip_len = round(clip["duration"] / self.tempo, 3)
        self.end_len = board.get("endcard", {}).get(fmt, {"ad": 3.5, "ad45": 3.5, "reels": 3.5, "youtube": 2.5, "feed": 3.5}[fmt])
        self.total = round(self.clip_len + self.end_len, 3)
        self.html, self.js, self.media = [], [], {}
        self.n = 0
        self.ai_shown = False
        self.next_enter, self.enter_n, self.next_bg, self.last_enter = None, 0, None, None
        self.flashes, self.flash_skipped = [], []   # błyski przyjęte / odrzucone odstępem albo limitem (flash_times)
        self.panel_busy = []
        self.side_windows = []
        self.hook_end = 0.0
        self.card_w = 888 if self.vertical else 700
        self.broll_html = []
        self.cards = []
        self.topic_cards = set()
        self.slates = []
        self.ai_until = 0.0
        self.split_windows = []   # (od, do) układu ekran-góra / MK-dół — napisy idą wtedy na szew

    @staticmethod
    def fix(word, fixes, previous=""):
        """Klucz „słowo” poprawia zawsze, klucz „poprzednie|słowo” tylko po tym słowie —
        „jako|Programista” → „programiści”, ale „Programista mówi” i „jeden programista” zostają."""
        for wrong, right in fixes.items():
            if wrong.startswith("_"):
                continue
            before, _, wrong = wrong.rpartition("|")
            if before and previous.strip(".,?!:;").lower() != before.lower():
                continue
            if word.strip(".,?!:;").lower() == wrong.lower():
                return word.replace(word.strip(".,?!:;"), right)
        return word

    def uid(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    def q(self, t):
        return round(round(t * FPS) / FPS, 4)

    # ── tło, wideo, panel ───────────────────────────────────────────────────
    def base(self):
        g, p = self.geo, self.pal
        face_x = FACE_CENTER_X[self.clip["source"]] / SOURCE_W * 100
        self.media["face.mp4"] = face_video(self.clip["id"], self.tempo)
        if self.vertical:
            self.html.append(
                f'<div id="video-wrap" style="left:0;top:0;width:{g["w"]}px;height:{g["face_h"]}px">'
                f'<div id="face-zoom" style="transform-origin:50% 40%">'
                f'<video id="face" src="media/face.mp4" playsinline data-has-audio="true" data-start="0" '
                f'data-duration="{self.clip_len}" data-track-index="0" style="object-position:{face_x:.1f}% 50%"></video></div>'
                f'<!--BROLL--><div class="face-fade"></div></div>'
                f'<div id="panel" style="top:{g["face_h"]}px;height:{g["h"] - g["face_h"]}px">'
                f'<div class="panel-grid"></div><div class="panel-rule"></div>'
                f'</div>')
        else:
            self.html.append(
                f'<div id="video-wrap" style="left:0;top:0;width:{g["w"]}px;height:{g["h"]}px">'
                f'<div id="face-zoom" style="transform-origin:{face_x:.1f}% 40%">'
                f'<video id="face" src="media/face.mp4" playsinline data-has-audio="true" data-start="0" '
                f'data-duration="{self.clip_len}" data-track-index="0" style="object-position:{face_x:.1f}% 50%"></video></div>'
                f'<!--BROLL--></div>'
                f'<div id="side-plate"></div>')
        if self.board.get("voice_only"):
            # przerywnik bez twarzy (Mateusz 05.11: „nie potrzebuję siebie pokazywać — zostawmy dźwięk,
            # resztę na planszach”): stałe tło pod planszami, kamera nigdy nie prześwituje
            # 16.11: tło W oknie wideo, nad twarzą i POD b-rollem — wcześniej (z-index 6 nad całym oknem)
            # zakrywało też b-roll i karty case'ów z dogrywek wychodziły czarne
            self.html.append('<!--VOICE-BACKDROP-->')
            if self.vertical:
                # pion: okno twarzy ma tylko górne face_h px — bez tego między planszami prześwitywał
                # dolny panel z linią podziału (16.11, wstawki z dogrywek w shortach)
                self.html.append('<style>#panel{display:none}#video-wrap{height:100%!important}</style>')

    def brand_mark(self):
        if self.brand["mark"] == "flowbiz":
            logo = self.pal["logo"]
            if logo != "flowbiz-ai.png":
                self.media[logo] = BRAND / logo
            return f'<img src="media/{logo}" alt="flowbiz AI" class="mark-img">'
        return f'<span class="mark-text"><b>AI</b> Słupsk</span>'

    def series_tag(self):
        if self.brand["mark"] != "flowbiz" or self.board.get("series_tag") is False:
            return ""
        return f'<div class="series-tag">{self.board.get("series_tag", SERIES_TAG)}</div>'

    # ── karty ───────────────────────────────────────────────────────────────
    def host(self, start, end, inner, zone="panel", track=2):
        """Karta w strefie: panel (9:16 dół) / side (16:9 prawa) / full / top."""
        cid = self.uid("c")
        start, end = self.q(start), self.q(min(end, self.total))
        if zone == "panel":
            self.panel_busy.append((start, end))
        self.cards.append((start, end, re.sub(r"<[^>]+>", " ", inner)))
        self.html.append(f'<div class="card-host clip zone-{zone}" id="{cid}" data-start="{start}" '
                         f'data-duration="{round(end - start, 4)}" data-track-index="{track}">'
                         f'<div class="card" id="{cid}-in">{self.series_tag()}{inner}</div></div>')
        rise = self.vertical or zone == "lower"
        self.js.append(f'tl.fromTo("#{cid}-in",{{opacity:0,y:{30 if rise else 0},x:{0 if rise else 60}}},'
                       f'{{opacity:1,y:0,x:0,duration:0.45,ease:"power3.out"}},{start});')
        self.js.append(f'tl.to("#{cid}-in",{{opacity:0,duration:0.3,ease:"power2.in"}},{round(end - 0.3, 4)});')
        if not self.vertical and zone == "side":
            self.side_windows.append((start, end))
        return cid

    def emit_side_windows(self):
        """16:9: sąsiednie okna panelu scalone — inaczej wyjazd i wjazd twarzy walczą o x."""
        if self.vertical:
            return
        self.js.insert(0, 'tl.set("#side-plate",{x:800},0);')
        merged = []
        for a, b in sorted(self.side_windows):
            if merged and a - merged[-1][1] < 1.4:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        for a, b in merged:
            self.side_window(max(a, 0.3), b)

    def side_window(self, start, end):
        # 16:9: twarz odjeżdża w lewo, z prawej wjeżdża płyta panelu
        self.js.append(f'tl.to("#video-wrap",{{x:-380,duration:0.6,ease:"power2.inOut"}},{round(start - 0.25, 4)});')
        self.js.append(f'tl.to("#side-plate",{{x:0,duration:0.6,ease:"power2.inOut"}},{round(start - 0.25, 4)});')
        self.js.append(f'tl.to("#video-wrap",{{x:0,duration:0.6,ease:"power2.inOut"}},{round(end - 0.1, 4)});')
        self.js.append(f'tl.to("#side-plate",{{x:800,duration:0.6,ease:"power2.inOut"}},{round(end - 0.1, 4)});')

    def stagger(self, selector, start, step=0.12, y=24):
        self.js.append(f'tl.fromTo("{selector}",{{opacity:0,y:{y},scale:0.92}},{{opacity:1,y:0,scale:1,'
                       f'duration:0.42,ease:"back.out(1.6)",stagger:{step}}},{self.q(start)});')

    def card_title(self, ev, start, end):
        """Kilka zdań: każde w swojej linii, kolejne dochodzi, gdy je mówię — nie wszystko naraz."""
        parts = sentences(ev["text"])
        largest = 92 if self.vertical else 76
        size = min([fit(ev["text"], self.card_w, largest, 3)] + [fit(p, self.card_w, largest, 2) for p in parts])
        body = "".join(f'<div class="sent">{self.words_html(p)}</div>' for p in parts)
        cid = self.host(start, end, f'<div class="kicker">{esc(ev.get("kicker", ""))}</div>'
                                    f'<div class="title" style="font-size:{size}px">{body}</div>'
                                    + (f'<div class="sub">{esc(ev["sub"])}</div>' if ev.get("sub") else ""),
                        ev.get("zone", self.default_zone()))
        times = self.sentence_times(parts, start + 0.15, end)
        for i, at in enumerate(times[:-1]):
            sel = f"#{cid} .sent:nth-child({i + 1}) .w"
            if i:
                self.js.append(f'tl.set("{sel}",{{opacity:0}},{self.q(start)});')
            self.stagger(sel, at, 0.06, 18)

    def card_logos(self, ev, start, end):
        """Pion: ikony narzędzi na osobnej planszy — w panelu pod twarzą giną.
        16:9: zostają w panelu bocznym (tam mają miejsce i się sprawdzają)."""
        if not self.vertical:
            items = self.logo_tiles(ev["items"], 84, 150, 600)
            cid = self.host(start, end, (f'<div class="kicker">{esc(ev["kicker"])}</div>' if ev.get("kicker") else "")
                            + f'<div class="logo-row">{items}</div>'
                            + (f'<div class="sub">{esc(ev["sub"])}</div>' if ev.get("sub") else ""),
                            ev.get("zone", self.default_zone()))
            self.stagger(f"#{cid} .logo-tile", start + 0.2, 0.14)
            return
        items = self.logo_tiles(ev["items"], 140, 240, 760)
        sid = self.slate(start, end, (f'<div class="kicker">{esc(ev["kicker"])}</div>' if ev.get("kicker") else "")
                         + f'<div class="logo-row">{items}</div>'
                         + (f'<div class="sub">{esc(ev["sub"])}</div>' if ev.get("sub") else ""))
        self.stagger(f"#{sid} .logo-tile", start + 0.2, 0.14)

    @staticmethod
    def logo_tiles(items, size, tile_w, row_w):
        """Kafelki logo; znak słowny (napis zamiast symbolu, np. Open Mercato) dostaje
        własny rząd na całą szerokość — w kwadratowym kafelku wychodzi nieczytelnie mały."""
        tiles = []
        for i in items:
            wide = logo_ratio(i["logo"]) > 2.5
            mark = logo_in_tile(i["logo"], size, row_w if wide else tile_w)
            name = "" if wide or not i.get("name") else f'<span>{esc(i["name"])}</span>'
            tiles.append(f'<div class="logo-tile{" wide" if wide else ""}">{mark}{name}</div>')
        return "".join(sorted(tiles, key=lambda t: ' wide"' in t))

    def cover(self):
        """Okładka: klip wyrwany z odcinka dostaje na pierwszym ekranie jedno zdanie kontekstu
        (Mateusz 9.10: „dobrze się słucha, ale musi być nadany kontekst na pierwszym ekranie”).
        Głos leci pod spodem, hook wchodzi po okładce. Ta klatka nadaje się też na okładkę rolki."""
        cover = self.board.get("cover")
        if not cover:
            return
        self.cover_end = cover.get("dur", 2.2)
        if self.poster_mode():
            self.cover_end = 0.0   # plakat siedzi na twarzy od pierwszej klatki (hook())
            return
        if cover.get("style") == "callout":
            # duże hasło na start (Mateusz 10.10: „AI W PRODUKCJI”, „AI SŁUPSK”) — 1,2 s,
            # potem od razu twarz z hookiem; test A/B wobec wersji bez hasła
            # hasło ma uderzać od krawędzi do krawędzi: rozmiar z najdłuższego słowa, każde w swojej linii
            longest = max(len(w.strip("*")) for w in cover["text"].split())
            size = int(min(300 if self.vertical else 260, (1000 if self.vertical else 1700) / (0.66 * longest)))
            sid = self.slate(0.0, self.cover_end,
                             (f'<div class="bt-label">{esc(cover["kicker"])}</div>' if cover.get("kicker") else "")
                             + f'<div class="callout" style="font-size:{size}px">{self.callout_lines(cover["text"])}</div>', instant=True)
            self.js.append(f'tl.fromTo("#{sid} .callout",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:0.35,ease:"power4.out"}},0);')
            self.flash(self.cover_end)
            return
        sid = self.slate(0.0, self.cover_end,
                         (f'<div class="kicker">{esc(cover["kicker"])}</div>' if cover.get("kicker") else "")
                         + f'<div class="slate-text" style="font-size:{fit(cover["text"], 900 if self.vertical else 1500, 104 if self.vertical else 110, 4)}px">{self.words_html(cover["text"])}</div>',
                         instant=True)
        self.js.append(f'tl.fromTo("#{sid} .slate-text .w",{{opacity:0.3}},{{opacity:1,duration:0.2,stagger:0.05}},0.05);')

    def callout_lines(self, text):
        """Każde słowo w swojej linii, ale krótkie (do 2 liter: „W”, „I”) dołącza do poprzedniego —
        samotne „W” w linii wygląda jak błąd."""
        lines = []
        for word in text.split():
            if lines and len(word.strip("*?")) <= 2:
                lines[-1] += " " + word
            else:
                lines.append(word)
        return "".join(f'<span class="w{" acc" if "*" in line else ""}">{esc(line.replace("*", ""))}</span>' for line in lines)

    def card_slate(self, ev, start, end):
        """Plansza: jedno zdanie na pełnym ekranie, głos leci pod spodem."""
        sid = self.slate(start, end, (f'<div class="kicker">{esc(ev["kicker"])}</div>' if ev.get("kicker") else "")
                         + f'<div class="slate-text" style="font-size:{fit(ev["text"], 900 if self.vertical else 1500, 110 if self.vertical else 120, 4)}px">{self.words_html(ev["text"])}</div>'
                         + (f'<div class="sub">{esc(ev["sub"])}</div>' if ev.get("sub") else ""), pip=ev.get("pip", False))
        self.stagger(f"#{sid} .slate-text .w", start + 0.12, 0.06, 18)

    def slate(self, start, end, inner, instant=False, pip=False, cls=""):
        sid = self.uid("s")
        start, end = self.q(start), self.q(end)
        self.slates.append((start, end))
        self.panel_busy.append((start, end))   # plansza zakrywa panel — bez karty tematu pod spodem
        pip = pip and not self.vertical and end - start >= 2.5
        if pip:
            # 16:9: twarz nie znika pod makietą — zjeżdża do okienka w prawym dolnym rogu
            self.js.append(f'tl.set("#video-wrap",{{zIndex:8}},{start});')
            self.js.append(f'tl.fromTo("#video-wrap",{{scale:1,x:0,y:0,borderRadius:0}},{{scale:0.27,x:-48,y:-48,borderRadius:110,'
                           f'duration:0.5,ease:"power3.inOut"}},{start});')
            self.js.append(f'tl.to("#video-wrap",{{scale:1,x:0,y:0,borderRadius:0,duration:0.5,ease:"power3.inOut"}},{round(end - 0.5, 4)});')
            self.js.append(f'tl.set("#video-wrap",{{zIndex:1}},{end});')
        bg, self.next_bg = getattr(self, "next_bg", None), None
        backdrop = '<div class="end-grid"></div>'
        if bg:
            # tło 3D z Higgsfield pod siatką: powolny najazd, żeby plansza nie stała martwo
            self.media[f"{bg}.png"] = BG3D / f"{bg}.png"
            backdrop = f'<img class="slate-bg" src="media/{bg}.png" alt="">' + backdrop
        self.html.append(f'<div class="slate clip{" pip" if pip else ""}{" " + cls if cls else ""}" id="{sid}" style="opacity:0" data-start="{start}" data-duration="{round(end - start, 4)}" '
                         f'data-track-index="8">{backdrop}<div class="slate-body">{self.series_tag()}{inner}</div></div>')
        if bg:
            self.js.append(f'tl.fromTo("#{sid} .slate-bg",{{scale:1.12,xPercent:-2}},{{scale:1,xPercent:2,duration:{round(end - start, 4)},ease:"none"}},{start});')
        enter = None if instant else self.take_enter()
        if enter == "swipe" and not self.flash_ok(start):   # belka światła liczy się jak błysk — inaczej przenikanie
            enter = self.last_enter = None
        if enter in ENTER_LAYERED:
            self.layered_enter(enter, sid, start)
        elif instant:
            self.js.append(f'tl.set("#{sid}",{{opacity:1}},{start});')
        elif enter in ENTER_FX:
            self.js.append(f'tl.set("#{sid}",{{opacity:1}},{start});')
            frm, to, dur = ENTER_FX[enter]
            self.js.append(f'tl.fromTo("#{sid}",{frm},{{...{to},duration:{dur},ease:"power3.inOut"}},{start});')
        else:
            self.js.append(f'tl.fromTo("#{sid}",{{opacity:0}},{{opacity:1,duration:0.22}},{start});')
        self.js.append(f'tl.fromTo("#{sid} .slate-body",{{scale:0.94}},{{scale:1,duration:0.5,ease:"power3.out"}},{start});')
        self.js.append(f'tl.to("#{sid}",{{opacity:0,duration:0.22}},{round(end - 0.22, 4)});')
        return sid

    def layered_enter(self, enter, sid, start):
        """Wejścia z dodatkową warstwą nad planszą (katalog przejść 12.12)."""
        q, accent = self.q, self.pal["accent"]
        lid = self.uid("x")
        if enter == "swipe":
            # miętowa belka przecina ekran po skosie, plansza odsłania się tuż za jej krawędzią
            self.html.append(f'<div class="fx-swipe clip" id="{lid}" data-start="{q(start)}" data-duration="0.7" data-track-index="9"><i></i></div>')
            self.js.append(f'tl.fromTo("#{lid} i",{{xPercent:-160}},{{xPercent:280,duration:0.6,ease:"power3.inOut"}},{q(start)});')
            self.js.append(f'tl.set("#{sid}",{{opacity:1}},{q(start)});')
            self.js.append(f'tl.fromTo("#{sid}",{{clipPath:"inset(0% 100% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:0.6,ease:"power3.inOut"}},{q(start + 0.06)});')
        elif enter == "bars":
            # pięć pasów marki spada z przesunięciem, zakrywa kadr i rozjeżdża się w dół, odsłaniając planszę
            bars = "".join(f'<i style="left:{k * 20}%"></i>' for k in range(5))
            self.html.append(f'<div class="fx-bars clip" id="{lid}" data-start="{q(start)}" data-duration="0.95" data-track-index="9">{bars}</div>')
            self.js.append(f'tl.fromTo("#{lid} i",{{yPercent:-100}},{{yPercent:0,duration:0.32,ease:"power3.in",stagger:0.05}},{q(start)});')
            self.js.append(f'tl.set("#{sid}",{{opacity:1}},{q(start + 0.5)});')
            self.js.append(f'tl.to("#{lid} i",{{yPercent:100,duration:0.32,ease:"power3.out",stagger:0.05}},{q(start + 0.5)});')
        else:   # glitch — krótko (0,35 s), do mocnych zmian tematu, nie częściej niż raz na blok
            self.html.append(f'<div class="fx-glitch clip" id="{lid}" data-start="{q(start)}" data-duration="0.4" data-track-index="9"><i></i><i></i><i></i></div>')
            self.js.append(f'tl.set("#{sid}",{{opacity:1}},{q(start)});')
            for k, (dx, clip) in enumerate([(-60, "inset(10% 0 62% 0)"), (40, "inset(48% 0 30% 0)"), (-24, "inset(76% 0 6% 0)"), (0, "inset(0% 0 0% 0)")]):
                self.js.append(f'tl.set("#{sid}",{{x:{dx},clipPath:"{clip}"}},{q(start + k * 0.07)});')
            self.js.append(f'tl.fromTo("#{lid} i",{{opacity:0.9,xPercent:-20}},{{opacity:0,xPercent:20,duration:0.3,stagger:0.04,ease:"steps(4)"}},{q(start)});')
            self.js.append(f'tl.set("#{sid}",{{clipPath:"none"}},{q(start + 0.3)});')

    def take_enter(self):
        """Przejście planszy: z pola `enter` zdarzenia albo kolejne z cyklu (MK 01.12: „masz sporo fajnych
        przejść… a wykorzystujesz cały czas to samo”). Okładka i plansza końcowa zostają przy przenikaniu."""
        enter, self.next_enter = getattr(self, "next_enter", None), None
        if enter == "auto":
            cycle = ENTER_CYCLE if self.vertical else ENTER_CYCLE_EPISODE
            enter = cycle[self.enter_n % len(cycle)]
            self.enter_n += 1
        self.last_enter = enter
        return enter

    def card_mockup(self, ev, start, end):
        """Makieta systemu na pełnym ekranie (tools/mockups.py), głos leci pod spodem."""
        from mockups import MOCKUPS
        before = len(self.html)
        MOCKUPS[ev["name"]](self, ev, start, end)
        # 15.12 (VacuActiv v16, standard rolek --anim): przybliżenie na element, o którym MK mówi — wjazd 0,4 s,
        # trzymanie, wyjazd. `zooms`: [{at: "+s" od startu planszy albo kotwica, scale, origin: [x, y] px kadru 1920×1080,
        # hold}]. Skaluje całą planszę (okienko z twarzą ma wyższy z-index, zostaje bez zmian).
        sid = next((m.group(1) for h in self.html[before:] for m in [re.search(r'class="slate[^"]*" id="(\w+)"', h)] if m), None)
        for z in ev.get("zooms", []) if sid else []:
            at = z["at"]
            t0 = start + float(at[1:]) if isinstance(at, str) and at.startswith("+") else self.clock.at(at, floor=start)
            hold = z.get("hold", 2.5)
            t0 = self.q(max(start + 0.7, min(t0, end - hold - 1.0)))
            t1 = self.q(t0 + 0.4 + hold)
            x, y = z["origin"]
            self.js.append(f'tl.to("#{sid}",{{scale:{z.get("scale", 1.6)},transformOrigin:"{x}px {y}px",duration:0.4,ease:"power3.inOut"}},{t0});')
            self.js.append(f'tl.to("#{sid}",{{scale:1,duration:0.4,ease:"power3.inOut"}},{t1});')

    def card_beat(self, ev, start, end):
        """Uderzenie na pełnym ekranie — efekty z systemu wstawek YouTube
        (projects/youtube/…/design_handoff_flowbiz_animation): strike = s02 (liczba +
        przekreślenie po skosie), burst = s08 (liczba z poświatą + cząstki), slam = s10
        (trzy linie + belka z wstrząsem). Wejście przez błysk bieli jak w tamtym montażu."""
        style, q = ev["style"], self.q
        width = 900 if self.vertical else 1600
        label = f'<div class="bt-label">{esc(ev.get("label", ""))}</div>' if ev.get("label") else ""
        if style == "strike":
            big = fit(ev["main"], width, 280 if not self.vertical else 200, 1, 90)
            # przekreślenie leży NA napisie (Mateusz 12.10: „ma być nad tekstem”), nie na całej planszy;
            # 13.10: końce w obrysie liter (z zaokrągleniem nie wystają przed i za napis)
            inner = (label + f'<div class="bt-main bt-acc" style="font-size:{big}px"><span class="bt-struck">{esc(ev["main"])}'
                     + '<i class="bt-strike"></i></span></div>'
                     + '<div class="bt-sub">' + "".join(f'<span class="w">{esc(w)}</span>' for w in ev.get("sub", [])) + '</div>')
        elif style == "burst":
            big = fit(ev["num"], width, 420 if not self.vertical else 300, 1, 120)
            inner = (label + f'<div class="bt-num" style="font-size:{big}px">{esc(ev["num"])}<div class="bt-burst">'
                     + "".join('<i></i>' for _ in range(10)) + '</div></div>'
                     + (f'<div class="bt-bottom">{esc(ev["bottom"])}</div>' if ev.get("bottom") else ""))
        elif style == "count":
            # akcent na liczbie (12.12): licznik od zera w pierścieniu, który domyka się razem z liczbą
            shown = f'{ev.get("prefix", "")}{ev["to"]}{ev.get("suffix", "")}'
            big = fit(shown, 560 if self.vertical else 620, 220, 1, 90)
            ring = 620 if self.vertical else 560
            inner = (label + f'<div class="bt-count" style="width:{ring}px;height:{ring}px"><svg viewBox="0 0 100 100"><circle class="bt-track" cx="50" cy="50" r="46"/>'
                     f'<circle class="bt-ring" cx="50" cy="50" r="46" pathLength="100"/></svg>'
                     f'<div class="bt-num" style="font-size:{big}px">{esc(ev.get("prefix", ""))}<span class="bt-val">{ev.get("from", 0)}</span>{esc(ev.get("suffix", ""))}</div></div>'
                     + (f'<div class="bt-bottom">{esc(ev["bottom"])}</div>' if ev.get("bottom") else ""))
        elif style == "reveal":
            # 13.12 (MK o o14-b3: „3 linie tekstu, przekreślenie… topornie… ciekawsze przejścia tekstowe”): słowa wychodzą
            # spod maski od dołu z rozmycia na ostrość, linia po linii na mowie (`at`), słowo z * dostaje marker
            sizes = [fit_tight(ln, 900 if self.vertical else 1500, 230 if self.vertical else 160) for ln in ev["lines"]]
            rows = "".join(f'<div class="rv-line" style="font-size:{sz}px">'
                           + " ".join(f'<span class="rv-m"><span class="rv-w{" rv-acc" if w.startswith("*") else ""}">'
                                      + (f'<i class="rv-hl"></i>' if w.startswith("*") else "") + f'<b>{esc(w.lstrip("*"))}</b></span></span>'
                                      for w in ln.split())
                           + '</div>' for ln, sz in zip(ev["lines"], sizes))
            inner = label + f'<div class="rv">{rows}</div>'
        elif style == "highlight":
            # zamiast przekreślenia: marker przesuwa się po słowie (13.12) — tekst gaśnie pod markerem do koloru tła
            big = fit_tight(ev["main"], 900 if self.vertical else 1500, 250)
            inner = (label + f'<div class="bt-main hl-main" style="font-size:{big}px"><span class="hl-box"><i class="hl-bar"></i>'
                     f'<span class="hl-txt">{esc(ev["main"])}</span></span></div>'
                     + '<div class="bt-sub">' + "".join(f'<span class="w">{esc(w)}</span>' for w in ev.get("sub", [])) + '</div>')
        elif style == "meter":
            # pasek „norma” wypełnia się do kreski limitu i przelewa za nią (13.12, pomysł z sesji --anim)
            track = 940 if self.vertical else 1300
            big = fit_tight(ev["title"], 900 if self.vertical else 1500, 220 if self.vertical else 160)
            inner = (label + f'<div class="mt-title" style="font-size:{big}px">{esc(ev["title"])}</div>'
                     f'<div class="mt" style="width:{track}px"><div class="mt-track"><i class="mt-fill"></i><i class="mt-over"></i></div>'
                     f'<div class="mt-limit"><span>{esc(ev.get("limit_label", "norma"))}</span></div>'
                     f'<div class="mt-val"><span class="mt-num">0</span>%</div></div>'
                     + '<div class="bt-sub">' + "".join(f'<span class="w">{esc(w)}</span>' for w in ev.get("sub", [])) + '</div>')
        elif style == "timeline":
            # krótka oś czasu: linia się rysuje, przystanki zapalają się po kolei, znacznik (np. „PRZED”) spada na odcinek
            stops = ev["stops"]
            axis = 980 if self.vertical else 1400
            big = fit_tight(ev.get("title", ""), 980 if self.vertical else 1500, 170 if self.vertical else 120, 2) if ev.get("title") else 0
            pos = [round(14 + i * 72 / (len(stops) - 1), 2) for i in range(len(stops))]   # podpisy przystanków mieszczą się w kadrze
            seg = ev.get("marker_between", [0, 1])
            mpos = (pos[seg[0]] + pos[seg[1]]) / 2
            inner = (label + (f'<div class="tl-title" style="font-size:{big}px">{self.words_html(ev["title"])}</div>' if big else "")
                     + f'<div class="tl" style="width:{axis}px"><i class="tl-line"></i>'
                     + "".join(f'<div class="tl-stop" style="left:{p}%"><i></i><span>{esc(s)}</span></div>' for p, s in zip(pos, stops))
                     + f'<div class="tl-mark" style="left:{mpos}%"><span>{esc(ev["marker"])}</span><i></i></div></div>')
        else:   # slam
            l1, l2, l3 = ev["lines"]
            # 16:9: trzy linie o 30% mniejsze — pełny rozmiar łamał się na dwie linie i wychodził z kadru (Mateusz 12.10)
            k = 1.0 if self.vertical else 0.7
            sizes = [int(fit(l1, width, 230, 1, 80) * k), int(fit(l2, width, 110, 1, 50) * k), int(fit(l3, width, 230, 1, 80) * k)]
            inner = (label + f'<div class="bt-l1" style="font-size:{sizes[0]}px">{esc(l1)}</div>'
                     f'<div class="bt-l2" style="font-size:{sizes[1]}px">{esc(l2)}</div><div class="bt-slam"></div>'
                     f'<div class="bt-l3" style="font-size:{sizes[2]}px">{esc(l3)}</div>')
        sid = self.slate(start, end, f'<div class="beat beat-{style}">{inner}</div>', pip=ev.get("pip", False))
        t = start + 0.1
        self.js.append(f'tl.fromTo("#{sid} .bt-label",{{opacity:0}},{{opacity:1,duration:0.3}},{q(t)});')
        if style == "strike":
            self.js.append(f'tl.fromTo("#{sid} .bt-main",{{opacity:0,x:120}},{{opacity:1,x:0,duration:0.45,ease:"back.out(1.7)"}},{q(t + 0.2)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-sub .w",{{opacity:0,y:15}},{{opacity:1,y:0,duration:0.35,stagger:0.08}},{q(t + 0.7)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-strike",{{scaleX:0}},{{scaleX:1,duration:0.25,ease:"power2.out"}},{q(t + 1.4)});')
        elif style == "burst":
            self.js.append(f'tl.fromTo("#{sid} .bt-num",{{opacity:0,scale:0}},{{opacity:1,scale:1.08,duration:0.55,ease:"power3.out"}},{q(t + 0.15)});')
            self.js.append(f'tl.to("#{sid} .bt-num",{{scale:1,duration:0.15}},{q(t + 0.7)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-bottom",{{opacity:0,y:25}},{{opacity:1,y:0,duration:0.4}},{q(t + 0.85)});')
            for i in range(10):
                angle = i * 36
                self.js.append(f'tl.fromTo("#{sid} .bt-burst i:nth-child({i + 1})",{{opacity:1,x:0,y:0}},'
                               f'{{opacity:0,x:Math.cos({angle}*Math.PI/180)*260,y:Math.sin({angle}*Math.PI/180)*260,duration:0.6,ease:"power2.out"}},{q(t + 0.75 + i * 0.03)});')
        elif style == "count":
            dur = ev.get("count_dur", 1.3)   # `dur` to czas całej planszy, nie liczenia
            self.js.append(f'tl.fromTo("#{sid} .bt-count",{{opacity:0,scale:0.7}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(1.6)"}},{q(t + 0.1)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-ring",{{strokeDashoffset:100}},{{strokeDashoffset:0,duration:{dur},ease:"power2.out"}},{q(t + 0.3)});')
            self.js.append(f'(function(){{var o={{v:{ev.get("from", 0)}}};tl.to(o,{{v:{ev["to"]},duration:{dur},ease:"power2.out",onUpdate:function(){{'
                           f'var e=document.querySelector("#{sid} .bt-val");if(e)e.textContent=Math.round(o.v)}}}},{q(t + 0.3)});}})();')
            self.js.append(f'tl.fromTo("#{sid} .bt-num",{{scale:1}},{{scale:1.12,duration:0.12,yoyo:true,repeat:1,ease:"power2.out"}},{q(t + 0.3 + dur)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-bottom",{{opacity:0,y:25}},{{opacity:1,y:0,duration:0.4}},{q(t + 0.5 + dur)});')
        elif style == "reveal":
            anchors = ev.get("at_lines") or []
            when = t + 0.15
            for k, _ in enumerate(ev["lines"]):
                if k < len(anchors) and anchors[k]:
                    when = max(when, min(end - 0.8, self.clock.at(anchors[k], floor=start - 0.3)))
                line = f'#{sid} .rv-line:nth-child({k + 1})'
                self.js.append(f'tl.fromTo("{line} .rv-w",{{yPercent:110,opacity:0,filter:"blur(14px)"}},'
                               f'{{yPercent:0,opacity:1,filter:"blur(0px)",duration:0.5,stagger:0.07,ease:"power3.out"}},{q(when)});')
                self.js.append(f'tl.fromTo("{line} .rv-hl",{{scaleX:0}},{{scaleX:1,duration:0.35,ease:"power2.inOut"}},{q(when + 0.45)});')
                self.js.append(f'tl.to("{line} .rv-acc b",{{color:"{self.pal["on_accent"]}",duration:0.12}},{q(when + 0.78)});')
                when += 0.45
        elif style == "highlight":
            mark = self.clock.at(ev["mark_at"], floor=start - 0.3) if ev.get("mark_at") else t + 0.9
            mark = min(max(mark, t + 0.6), end - 0.7)
            self.js.append(f'tl.fromTo("#{sid} .hl-main",{{opacity:0,y:60,filter:"blur(12px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:0.45,ease:"power3.out"}},{q(t + 0.15)});')
            self.js.append(f'tl.fromTo("#{sid} .hl-bar",{{scaleX:0}},{{scaleX:1,duration:0.45,ease:"power2.inOut"}},{q(mark)});')
            self.js.append(f'tl.to("#{sid} .hl-txt",{{color:"{self.pal["on_accent"]}",duration:0.2}},{q(mark + 0.15)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-sub .w",{{opacity:0,y:15}},{{opacity:1,y:0,duration:0.35,stagger:0.08}},{q(mark + 0.4)});')
        elif style == "meter":
            over = ev.get("to", 140)
            limit_at = 100 / over * 100   # kreska limitu w % szerokości toru
            self.js.append(f'tl.set("#{sid} .mt-limit",{{left:"{limit_at:.2f}%"}},{q(start)});')
            self.js.append(f'tl.fromTo("#{sid} .mt-title",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{q(t + 0.1)});')
            self.js.append(f'tl.fromTo("#{sid} .mt-fill",{{width:"0%"}},{{width:"{limit_at:.2f}%",duration:1.0,ease:"power1.inOut"}},{q(t + 0.4)});')
            self.js.append(f'tl.fromTo("#{sid} .mt-over",{{left:"{limit_at:.2f}%",width:"0%"}},{{width:"{100 - limit_at:.2f}%",duration:0.5,ease:"power2.in"}},{q(t + 1.45)});')
            self.js.append(f'(function(){{var o={{v:0}};tl.to(o,{{v:100,duration:1.0,ease:"power1.inOut",onUpdate:function(){{var e=document.querySelector("#{sid} .mt-num");if(e)e.textContent=Math.round(o.v)}}}},{q(t + 0.4)});'
                           f'tl.to(o,{{v:{over},duration:0.5,ease:"power2.in",onUpdate:function(){{var e=document.querySelector("#{sid} .mt-num");if(e)e.textContent=Math.round(o.v)}}}},{q(t + 1.45)});}})();')
            for k, dx in enumerate((-8, 8, -4, 0)):
                self.js.append(f'tl.to("#{sid} .mt",{{x:{dx},duration:0.05,ease:"none"}},{q(t + 1.95 + k * 0.05)});')
            self.js.append(f'tl.to("#{sid} .mt-val",{{color:"{self.pal["accent2"]}",scale:1.15,duration:0.15}},{q(t + 1.95)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-sub .w",{{opacity:0,y:15}},{{opacity:1,y:0,duration:0.35,stagger:0.08}},{q(t + 2.2)});')
        elif style == "timeline":
            n = len(ev["stops"])
            self.js.append(f'tl.fromTo("#{sid} .tl-title .w",{{opacity:0,y:40,filter:"blur(10px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:0.4,stagger:0.06,ease:"power3.out"}},{q(t + 0.1)});')
            self.js.append(f'tl.fromTo("#{sid} .tl-line",{{scaleX:0}},{{scaleX:1,duration:0.8,ease:"power2.inOut"}},{q(t + 0.35)});')
            self.js.append(f'tl.fromTo("#{sid} .tl-stop",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.3,stagger:{0.8 / max(n - 1, 1):.3f}}},{q(t + 0.35)});')
            mark = self.clock.at(ev["marker_at"], floor=start - 0.3) if ev.get("marker_at") else t + 1.3
            mark = min(max(mark, t + 1.2), end - 0.7)
            self.js.append(f'tl.fromTo("#{sid} .tl-mark",{{opacity:0,y:-120}},{{opacity:1,y:0,duration:0.45,ease:"bounce.out"}},{q(mark)});')
        else:
            for k, line in enumerate(("l1", "l2", "l3")):
                self.js.append(f'tl.fromTo("#{sid} .bt-{line}",{{opacity:0,x:-100}},{{opacity:1,x:0,duration:0.42,ease:"back.out(1.6)"}},{q(t + 0.15 + k * 0.2)});')
            self.js.append(f'tl.fromTo("#{sid} .bt-slam",{{opacity:0,scaleX:0}},{{opacity:1,scaleX:1,duration:0.2,ease:"power4.out"}},{q(t + 0.95)});')
            for k, dx in enumerate((-6, 6, -3, 0)):
                self.js.append(f'tl.to("#{sid} .beat",{{x:{dx},duration:0.05,ease:"none"}},{q(t + 0.95 + k * 0.05)});')
        if self.last_enter not in ENTER_LAYERED:   # wejście z warstwą samo jest przejściem — bez błysku na nim
            self.flash(start)

    def pick_zone(self):
        if not hasattr(self, "zone_rng"):
            self.zone_rng, self.zone_history = random.Random(self.clip["id"]), []
        options = ["side", "lower"]
        if self.zone_history[-2:] in (["side", "side"], ["lower", "lower"]):
            options.remove(self.zone_history[-1])   # nie trzy razy z rzędu
        zone = self.zone_rng.choice(options)
        self.zone_history.append(zone)
        return zone

    def flash_ok(self, at):
        """Czy w tej chwili wolno błysnąć (flash_times: odstęp, limit, pole `"flash"`); przyjęty trafia do self.flashes."""
        limit = None if self.fmt == "youtube" else FLASH_MAX_REEL
        if flash_times([at], self.flashes, self.board.get("flash"), limit):
            self.flashes.append(round(at, 3))
            return True
        self.flash_skipped.append(round(at, 3))
        return False

    def flash(self, at):
        """Przejście przez błysk bieli (0,2 s) — jak w montażu wstawek YouTube; tylko gdy flash_ok (MK 17.12:
        „nie za dużo tych efektów, refleksu… co chwilę przeskakuje, to denerwuje”, potem: „tylko przy ewidentnym cięciu”)."""
        if not self.flash_ok(at):
            return
        fid = self.uid("f")
        self.html.append(f'<div class="flash clip" id="{fid}" data-start="{self.q(max(0, at - 0.1))}" data-duration="0.3" data-track-index="9"></div>')
        self.js.append(f'tl.fromTo("#{fid}",{{opacity:0}},{{opacity:0.85,duration:0.1,ease:"power2.in",yoyo:true,repeat:1}},{self.q(max(0, at - 0.1))});')

    def card_stat(self, ev, start, end):
        shown = f'{ev.get("prefix", "")}{ev["to"]}{ev.get("suffix", "")}'
        k = fit(shown, self.card_w, 260, 1, 120) / 260
        side = f'style="font-size:{int(84 * k)}px"'
        cid = self.host(start, end,
                        f'<div class="kicker">{esc(ev.get("kicker", ""))}</div>'
                        f'<div class="stat"><span class="pre" {side}>{esc(ev.get("prefix", ""))}</span>'
                        f'<span class="num" id="SID" style="font-size:{int(260 * k)}px">{ev["from"]}</span>'
                        f'<span class="suf" {side}>{esc(ev.get("suffix", ""))}</span></div>'
                        f'<div class="sub">{esc(ev.get("label", ""))}</div>', ev.get("zone", self.default_zone()))
        self.html[-1] = self.html[-1].replace('id="SID"', f'id="{cid}-num"')
        self.js.append(f'(function(){{var o={{v:{ev["from"]}}};tl.to(o,{{v:{ev["to"]},duration:{ev.get("dur", 1.2)},'
                       f'ease:"power2.out",onUpdate:function(){{var e=document.getElementById("{cid}-num");'
                       f'if(e)e.textContent=Math.round(o.v)}}}},{self.q(start + 0.3)});}})();')

    def card_compare(self, ev, start, end):
        left, right = ev["before"], ev["after"]
        cid = self.host(start, end,
                        f'<div class="kicker">{esc(ev.get("kicker", ""))}</div><div class="compare">'
                        f'<div class="side before"><span class="tag">PRZED</span><b style="font-size:{self.compare_px(left["value"])}px">{esc(left["value"])}</b><span>{esc(left["label"])}</span></div>'
                        f'<div class="arrow">{"→" if self.vertical else "↓"}</div>'
                        f'<div class="side after"><span class="tag">PO</span><b style="font-size:{self.compare_px(right["value"])}px">{esc(right["value"])}</b><span>{esc(right["label"])}</span></div></div>',
                        ev.get("zone", self.default_zone()))
        self.js.append(f'tl.fromTo("#{cid} .before",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.4}},{self.q(start + 0.15)});')
        self.js.append(f'tl.fromTo("#{cid} .after",{{opacity:0,x:40}},{{opacity:1,x:0,duration:0.4}},'
                       f'{self.q(self.clock.at(ev["after_at"]) if ev.get("after_at") else start + 0.9)});')
        self.js.append(f'tl.fromTo("#{cid} .before b",{{color:"{self.pal["text"]}"}},{{color:"{self.pal["danger"]}",'
                       f'textDecorationColor:"{self.pal["danger"]}",duration:0.3}},{self.q(start + 1.2)});')

    def compare_px(self, value):
        # pion: dwie kolumny po ~340 px; 16:9: karty jedna pod drugą, ~640 px
        return fit(value, 340 if self.vertical else 640, 74 if self.vertical else 90, 2 if self.vertical else 1, 40)

    def card_list(self, ev, start, end):
        # jeden rozmiar dla całej listy — punkty mają wyglądać tak samo (Mateusz 9.10);
        # długie zdanie to sygnał, że punkt trzeba skrócić do hasła
        for it in ev["items"]:
            if len(it["text"]) > 22:
                print(f"  ⚠ punkt listy „{it['text']}” ({len(it['text'])} zn.) — skróć do hasła")
        size = min(fit(it["text"], self.card_w - (200 if it.get("logo") else 140), 44 if self.vertical else 38, 1, 28)
                   for it in ev["items"])
        rows = "".join(f'<div class="li" data-i="{i}"><span class="n">{i + 1}</span>'
                       f'{logo(it["logo"], 40) if it.get("logo") else ""}<span class="t" style="font-size:{size}px">{esc(it["text"])}</span></div>'
                       for i, it in enumerate(ev["items"]))
        cid = self.host(start, end, f'<div class="kicker">{esc(ev.get("kicker", ""))}</div><div class="list{" dense" if len(ev["items"]) >= 4 else ""}">{rows}</div>',
                        ev.get("zone", self.default_zone()))
        for i, it in enumerate(ev["items"]):
            t = self.clock.at(it["at"]) if it.get("at") else start + 0.3 + i * 0.5
            self.js.append(f'tl.fromTo("#{cid} .li[data-i=\'{i}\']",{{opacity:0.22,x:-30}},{{opacity:1,x:0,duration:0.35,ease:"power3.out"}},{self.q(t)});')
            self.js.append(f'tl.to("#{cid} .li[data-i=\'{i}\'] .n",{{backgroundColor:"{self.pal["accent"]}",color:"{self.pal["on_accent"]}",duration:0.2}},{self.q(t)});')

    def card_chat(self, ev, start, end):
        app = ev.get("app", "telegram")
        msgs = "".join(f'<div class="msg {m["side"]}" data-i="{i}">{esc(m["text"])}'
                       + ('<div class="btns"><span>✓ Zatwierdź</span><span>Edytuj</span></div>' if m.get("buttons") else "")
                       + '</div>' for i, m in enumerate(ev["messages"]))
        cid = self.host(start, end,
                        f'<div class="phone"><div class="phone-head">{logo(app, 34)}<b>{esc(ev.get("bot", "Agent firmy"))}</b>'
                        f'<span>bot · online</span></div><div class="chat">{msgs}</div></div>',
                        ev.get("zone", self.default_zone()))
        for i, m in enumerate(ev["messages"]):
            t = self.clock.at(m["at"]) if m.get("at") else start + 0.4 + i * 0.9
            self.js.append(f'tl.fromTo("#{cid} .msg[data-i=\'{i}\']",{{opacity:0,y:20,scale:0.94}},'
                           f'{{opacity:1,y:0,scale:1,duration:0.35,ease:"back.out(1.7)"}},{self.q(t)});')

    def card_quote(self, ev, start, end):
        cid = self.host(start, end, f'<div class="quote" style="font-size:{fit(ev["text"] + "„”", self.card_w, 74, 4)}px">„{self.words_html(ev["text"])}”</div>'
                                    + (f'<div class="sub">{esc(ev["sub"])}</div>' if ev.get("sub") else ""),
                        ev.get("zone", self.default_zone()))
        self.stagger(f"#{cid} .quote .w", start + 0.1, 0.05, 14)

    def broll(self, ev, start, end):
        """Przebitka: w pionie zastępuje twarz (panel z kartami zostaje), w 16:9 pełny kadr.
        `full` + `src_v`: klocek animacji na cały ekran pionu (np. 9:16 z projects/flowbiz) —
        w ramce twarzy (1080×1215) zostałby obcięty."""
        src = ev.get("src_v", ev["src"]) if self.vertical else ev["src"]
        name = Path(src).name
        self.media[name] = media_source(src)
        if ev.get("full") and self.vertical:
            bid, start, end = self.uid("b"), self.q(start), self.q(end)
            self.slates.append((start, end))
            self.panel_busy.append((start, end))
            self.html.append(f'<div class="broll-full clip" id="{bid}" data-start="{start}" data-duration="{round(end - start, 4)}" data-track-index="8">'
                             f'<video id="{bid}-v" class="clip" src="media/{name}" muted playsinline data-start="{start}" '
                             f'data-duration="{round(end - start, 4)}" data-media-start="{ev.get("from", 0)}" data-track-index="10"></video></div>')
            self.flash(start)
            return
        bid = self.uid("b")
        start, end = self.q(start), self.q(end)
        # w ramce wideo: w pionie kurczy się razem z twarzą po hooku, w 16:9 odjeżdża pod panel boczny
        if name.lower().endswith((".jpg", ".jpeg", ".png")):
            # nieożywiony kadr (np. s08, s12) — ruch daje sam najazd Ken Burns niżej
            media = (f'<img id="{bid}-v" class="clip broll-still" src="media/{name}" alt="" data-start="{start}" '
                     f'data-duration="{round(end - start, 4)}" data-track-index="1">')
        else:
            media = (f'<video id="{bid}-v" class="clip" src="media/{name}" muted playsinline data-start="{start}" '
                     f'data-duration="{round(end - start, 4)}" data-media-start="{ev.get("from", 0)}" data-track-index="1"></video>')
        head = ""
        if ev.get("title"):
            # przebitka z nagłówkiem: dół z gradientem albo duże hasło na środku (center)
            cls = "broll-center" if ev.get("center") else "broll-head"
            size = fit(ev["title"], 1500 if not self.vertical else 900, 150 if ev.get("center") else 96, 2, 48)
            head = (f'<div class="{cls}">' + (f'<div class="kicker">{esc(ev["kicker"])}</div>' if ev.get("kicker") else "")
                    + f'<div class="broll-title" style="font-size:{size}px">{self.words_html(ev["title"])}</div></div>')
        self.broll_html.append(f'<div class="broll" id="{bid}">' + media + head
                         + (f'<div class="broll-label">{esc(ev["label"])}</div>' if ev.get("label") and not head else "") + '</div>')
        if head:
            self.js.append(f'tl.fromTo("#{bid} .broll-title .w",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.35,stagger:0.08,ease:"power3.out"}},{self.q(start + 0.25)});')
            self.cards.append((start, end, ev["title"]))   # napisy nie dublują nagłówka
        self.js.append(f'tl.set("#{bid}",{{opacity:1}},{start});tl.set("#{bid}",{{opacity:0}},{end});')
        # 22.11 (MK: „etykieta ucieka poza ekran przy przybliżeniu”): najazd tylko na obraz — podpis i nagłówek stoją
        zoom = (1.0, 1.1) if ev.get("ken", "in") == "in" else (1.1, 1.0)
        self.js.append(f'tl.fromTo("#{bid}-v",{{scale:{zoom[0]}}},{{scale:{zoom[1]},duration:{round(end - start, 3)},ease:"none"}},{start});')
        if ev.get("ai", True) and not self.ai_shown:
            self.ai_shown = True
            # znak AI dotyczy przebitki — nie może zostać na twarzy po jej końcu
            self.ai_until = start + min(3.2, end - start)
            self.ai_label(start, self.ai_until - start)
        if ev.get("label"):
            # podpis dopiero po znaku AI — dwa napisy u góry naraz to już natłok
            shown = max(start + 0.2, self.hook_end + 0.15, self.ai_until + 0.1)
            self.js.append(f'tl.set("#{bid} .broll-label",{{opacity:0}},0);')
            if end - shown > 0.8:
                self.js.append(f'tl.fromTo("#{bid} .broll-label",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.35}},{self.q(shown)});')

    # układ ekran-góra / MK-dół (MK 10.12: „u góry pokazywać ekran, a na dole była moja postać”)
    SPLIT_SCREEN_Y, SPLIT_SCREEN_H, SPLIT_FACE_Y = 190, 810, 1100   # szew z napisami 1000–1100

    def card_split(self, ev, start, end):
        """Ekran systemu u góry na całą szerokość (ścieżka z tools/split_screen.py: synchronizacja z mową,
        przybliżenia na klikany element), pod nim kamera z twarzą; napisy na szwie między nimi.
        `labels`: podpisy na ekranie (np. „10 minut później”, zakryty terminal) — [{at, until, kicker, text}]."""
        if not self.vertical:
            raise SystemExit("split: układ tylko dla pionu 9:16")
        name = Path(ev["src"]).name
        self.media[name] = media_source(ev["src"])
        sid, start, end = self.uid("sp"), self.q(start), self.q(end)
        dur = round(end - start, 4)
        self.panel_busy.append((start, end))
        self.split_windows.append((start, end))
        face_x = FACE_CENTER_X[self.clip["source"]] / SOURCE_W * 100
        kicker = ev.get("kicker") or self.board.get("topic", {}).get("kicker", "")
        labels = ""
        for k, lab in enumerate(ev.get("labels", [])):
            la = self.q(max(start, self.clock.at(lab["at"], floor=start - 0.3)))
            lb = self.q(min(end, self.clock.at(lab["until"], base=la, floor=la) if "until" in lab else la + 2.5))
            lid = f"{sid}-l{k}"
            labels += (f'<div class="split-label" id="{lid}"><div class="kicker">{esc(lab.get("kicker", ""))}</div>'
                       f'<div class="split-label-text">{self.words_html(lab["text"])}</div></div>')
            self.js.append(f'tl.set("#{lid}",{{opacity:0}},0);'
                           f'tl.fromTo("#{lid}",{{opacity:0,scale:.92}},{{opacity:1,scale:1,duration:.3,ease:"back.out(1.6)"}},{la});'
                           f'tl.to("#{lid}",{{opacity:0,duration:.2}},{self.q(max(la + 0.3, lb - 0.2))});')
            self.cards.append((la, lb, lab["text"]))   # napisy nie dublują podpisu
        self.html.append(
            # okno bez data-start (widoczność z osi GSAP) — wideo w środku ma własne data-start; zagnieżdżone okna z czasem
            # rozjeżdżają klatki źródła (ostrzeżenie hyperframes 10.12)
            f'<div class="split" id="{sid}" style="opacity:0">'
            f'<div class="split-top"><span class="split-live"><i></i>Pokazuję na żywo</span>'
            f'<span class="split-kicker">{esc(kicker)}</span></div>'
            f'<div class="split-screen"><video id="{sid}-s" class="clip" src="media/{name}" muted playsinline '
            f'data-start="{start}" data-duration="{dur}" data-media-start="{start}" data-track-index="11"></video>{labels}</div>'
            f'<div class="split-face"><div class="split-fz"><video id="{sid}-f" class="clip" src="media/face.mp4" muted playsinline '
            f'data-start="{start}" data-duration="{dur}" data-media-start="{start}" data-track-index="12" '
            f'style="object-position:{face_x:.1f}% 50%"></video></div></div></div>')
        # wejście: ekran zjeżdża z góry, twarz wjeżdża z dołu (twarz w pełnym kadrze → twarz na dole bez skoku głosu)
        self.js.append(f'tl.set("#{sid}",{{opacity:1}},{start});tl.set("#{sid}",{{opacity:0}},{end});')
        self.js.append(f'tl.fromTo("#{sid} .split-screen",{{yPercent:-12,opacity:0}},{{yPercent:0,opacity:1,duration:.35,ease:"power3.out"}},{start});'
                       f'tl.fromTo("#{sid} .split-face",{{yPercent:10}},{{yPercent:0,duration:.35,ease:"power3.out"}},{start});')

    def ai_label(self, start, dur):
        # art. 50 ust. 4 AI Act: przy pierwszej ekspozycji, u góry kadru (dół zasłania UI)
        place = "left:40px;top:318px" if self.vertical else "right:40px;top:40px"
        self.html.append(f'<div class="ai-label clip" id="{self.uid('ai')}" style="{place}" data-start="{start}" data-duration="{round(dur, 3)}" data-track-index="5">'
                         f'<span class="ai-dot">AI</span>Ujęcie wygenerowane przez AI</div>')

    # ── stałe warstwy formatu ───────────────────────────────────────────────
    def hook(self):
        hook = self.board.get("hook")
        if not hook or self.fmt == "youtube":
            return
        end = max(self.clock.at(hook.get("until", 3.0), floor=0), self.cover_end + 2.5)
        self.hook_end = end
        if self.poster_mode():
            self.poster(hook, end)
            return
        parts = sentences(hook["text"])
        times = self.sentence_times(parts, self.cover_end, end)
        # jeden rozmiar dla wszystkich zdań — bez przeskoku fontu przy zmianie
        size = min(fit(p, 830, 76, 3, 52) for p in parts)
        accent = hook.get("accent", [])
        cid = self.uid("h")
        # zdania leżą w jednej komórce siatki: karta ma wysokość najdłuższego, nic nie skacze
        text = "".join(f'<div class="hook-sent">{self.words_html(p, accent=accent)}</div>' for p in parts)
        self.hook_words = {norm(w) for w in hook["text"].replace("*", "").split() if len(norm(w)) >= 4}
        visual = self.hook_visual(hook.get("visual"))
        self.html.append(f'<div class="hook clip" id="{cid}" data-start="{self.q(self.cover_end)}" data-duration="{self.q(end - self.cover_end)}" data-track-index="4">'
                         f'<div class="hook-in">{visual}<div class="hook-text" style="font-size:{size}px">{text}</div></div></div>')
        self.js.append(f'tl.fromTo("#{cid} .hook-in",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{self.q(self.cover_end + 0.05)});')
        if visual:
            self.js.append(f'tl.fromTo("#{cid} .hv-pop",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.45,ease:"back.out(1.8)",stagger:0.22}},{self.q(self.cover_end + 0.2)});')
            self.js.extend(js.replace("#ID", f"#{cid}") for js in self.hook_visual_js(hook.get("visual"), end))
        for i, start in enumerate(times[:-1]):
            sel = f"#{cid} .hook-sent:nth-child({i + 1})"
            if i:
                self.js.append(f'tl.set("{sel}",{{opacity:0}},{self.q(self.cover_end)});')
                self.js.append(f'tl.to("#{cid} .hook-sent:nth-child({i})",{{opacity:0,duration:0.15}},{self.q(start - 0.15)});')
                self.js.append(f'tl.set("{sel}",{{opacity:1}},{self.q(start)});')
            self.js.append(f'tl.fromTo("{sel} .w",{{opacity:0.25}},{{opacity:1,duration:0.2,stagger:0.07}},{self.q(start + 0.15)});')
        self.js.append(f'tl.to("#{cid} .hook-in",{{opacity:0,duration:0.25}},{self.q(end - 0.25)});')

    def poster_mode(self):
        """Pierwszy ekran pionu jak grafika reklamowa (Mateusz 13.10: „żeby pierwszy ekran bardziej
        konwertował, był lepiej ułożony i zachęcał do obejrzenia”): twarz od pierwszej klatki,
        na dole etykieta serii, nadtytuł w jednej linii, nagłówek z liczbą w ramce, jedno
        dopowiedzenie. Zastępuje czarną okładkę i kartę hooka; „callout” (test A/B) zostaje."""
        return (self.vertical and bool(self.board.get("hook")) and self.board.get("poster", True)
                and self.board.get("cover", {}).get("style") != "callout")

    def poster_headline(self, text):
        """[fraza] = ramka w kolorze akcentu (jedna na nagłówek, bez łamania); bez nawiasów ramkę
        dostaje pierwsze słowo z gwiazdką — z następnym, gdy to liczba („*5 minut”)."""
        if "[" not in text:
            words = text.split()
            for i, w in enumerate(words):
                if w.startswith("*"):
                    span = 2 if re.match(r"\*\d", w) and i + 1 < len(words) else 1
                    words[i:i + span] = ["[" + " ".join(x.lstrip("*") for x in words[i:i + span]) + "]"]
                    break
            text = " ".join(words)
        out = []
        for part in re.split(r"(\[[^\]]+\])", text):
            if part.startswith("["):
                out.append(f'<span class="pbox">{esc(part[1:-1].replace("*", ""))}</span>')
            elif part.strip():
                out.append(self.words_html(part.strip()))
        joined = re.sub(r'</span> <span class="w">([.,?!:;…]+)</span>', r'</span><span class="w pn">\1</span>', " ".join(out))
        return glue_short_words(joined)

    def poster_split(self, hook, end):
        """Okładka pół na pół (MK 10.12: „okładki dawaj takie, żeby było pół na pół, żeby było widać system, a nie tylko
        moją twarz”): u góry ostry ekran systemu z kluczowego momentu (`hook.poster_split.img`, kadr z
        packaging/covers/ — nazwy firm demo zamazane), na szwie mocny nagłówek (linia `poster_split.lead` +
        główne słowo `poster_split.main` ~12–14% wysokości kadru), na dole twarz (kamera, od czoła do piersi)."""
        spec = hook["poster_split"]
        img = PROJECT / spec["img"]
        self.media[img.name] = img
        cid = self.uid("ps")
        main, lead = spec["main"], spec.get("lead", "")
        main_size = int(min(230, fit(main, 1000, 230, 1, 120)))
        lead_size = int(min(76, fit(lead.replace("*", ""), 990, 76, 1, 40))) if lead else 0
        face_x = FACE_CENTER_X[self.clip["source"]] / SOURCE_W * 100
        self.hook_words = {norm(w) for w in (lead + " " + main + " " + hook["text"]).replace("*", "").split() if len(norm(w)) >= 4}
        self.split_windows.append((0.0, self.q(end)))
        self.html.append(
            f'<div class="psplit clip" id="{cid}" data-start="0" data-duration="{self.q(end)}" data-track-index="6">'
            f'<div class="split-top">{self.poster_logos(hook).replace("plogos", "plogos ps-logos")}'
            f'<span class="split-live"><i></i>Pokazuję na żywo</span></div>'
            f'<div class="ps-screen"><img src="media/{img.name}" alt=""></div>'
            f'<div class="split-face ps-face"><div class="split-fz"><video id="{cid}-f" class="clip" src="media/face.mp4" muted playsinline '
            f'data-start="0" data-duration="{self.q(end)}" data-media-start="0" data-track-index="12" '
            f'style="object-position:{face_x:.1f}% 50%"></video></div></div>'
            f'<div class="ps-band">' + "".join(
                (f'<div class="ps-main" style="font-size:{main_size}px">{esc(main.replace("*", ""))}</div>',
                 f'<div class="ps-lead" style="font-size:{lead_size}px">{self.words_html(lead)}</div>' if lead else "")
                [::1 if spec.get("main_first") else -1]) + '</div></div>')
        self.js.append(f'tl.fromTo("#{cid} .ps-main",{{scale:1}},{{scale:1.05,duration:0.18,yoyo:true,repeat:1,ease:"power2.out"}},0.35);')
        self.js.append(f'tl.to("#{cid}",{{opacity:0,duration:0.25}},{self.q(end - 0.25)});')

    def poster(self, hook, end):
        if hook.get("poster_split") and self.vertical:
            return self.poster_split(hook, end)
        g = self.geo
        cover = self.board.get("cover", {})
        parts = sentences(hook["text"])
        head = hook.get("poster", parts[0])
        sub = hook.get("poster_sub", " ".join(parts[1:]) if len(parts) > 1 else "")
        width = g["w"] - 44 - 132
        size = fit(head.replace("[", "").replace("]", ""), width - 40, 100 if g["h"] > 1500 else 84, 3, 56)
        kicker = cover.get("kicker") or hook.get("kicker", "")
        kicker_size = int(min(30, (width - 10) / (0.74 * max(len(kicker), 1))))
        cid = self.uid("p")
        self.hook_words = {norm(w) for w in hook["text"].replace("*", "").split() if len(norm(w)) >= 4}
        self.html.append(
            f'<div class="poster-scrim clip" id="{cid}-s" data-start="0" data-duration="{self.q(end)}" data-track-index="4"></div>'
            f'<div class="poster clip" id="{cid}" data-start="0" data-duration="{self.q(end)}" data-track-index="5">'
            f'{self.poster_logos(hook)}{self.series_tag()}'
            + (f'<div class="pkicker" style="font-size:{kicker_size}px">{esc(kicker)}</div>' if kicker else "")
            + f'<div class="phead" style="font-size:{size}px">{self.poster_headline(head)}</div>'
            # dwa ostatnie słowa razem — bez wdowy („je / sam.”)
            + (f'<div class="psub">{"&nbsp;".join(esc(sub.replace("*", "")).rsplit(" ", 1))}</div>' if sub else "")
            + '</div>')
        self.js.append(f'tl.fromTo("#{cid} .pbox",{{scale:1}},{{scale:1.06,duration:0.18,yoyo:true,repeat:1,ease:"power2.out"}},0.35);')
        # ikony widoczne od klatki 0 (okładka = klatka 0), potem jedna fala podskoku
        self.js.append(f'tl.fromTo("#{cid} .plogo",{{scale:1}},{{scale:1.12,duration:0.16,yoyo:true,repeat:1,ease:"power2.out",stagger:0.1}},0.15);')
        self.js.append(f'tl.to(["#{cid}","#{cid}-s"],{{opacity:0,duration:0.25}},{self.q(end - 0.25)});')

    def poster_logos(self, hook):
        """Ikony narzędzi nad etykietą serii (MK 01.12: „ikona asystenta AI, narzędzi, które wykorzystuję” —
        rolka ma być chętniej klikana). `hook.poster_logos`: nazwy z packaging/brand/logos albo {"img": plik}."""
        items = hook.get("poster_logos") or []
        if not items:
            return ""
        tiles = []
        for it in items:
            if isinstance(it, dict) and it.get("img"):
                self.media[Path(it["img"]).name] = BRAND / it["img"]
                tiles.append(f'<span class="plogo"><img src="media/{Path(it["img"]).name}" alt=""></span>')
            elif logo_ratio(it) > 2.5:
                # znak słowny (Open Mercato) w kwadracie wychodził jako kreska — szeroki kafelek
                tiles.append(f'<span class="plogo wide">{logo(it, 46)}</span>')
            else:
                tiles.append(f'<span class="plogo">{logo_in_tile(it, 74, 96)}</span>')
        return f'<div class="plogos">{"".join(tiles)}</div>'

    def hook_visual(self, visual):
        """Grafika nad zdaniem hooka: ikona, A vs B, przepływ, logo narzędzi albo licznik."""
        if not visual:
            return ""
        kind = visual["kind"]
        if kind == "icon":
            return f'<div class="hv">{self.hook_item(visual)}</div>'
        if kind == "logos":
            return '<div class="hv">' + "".join(self.hook_item({"logo": name}) for name in visual["items"]) + '</div>'
        if kind == "meter":
            return (f'<div class="hv hv-meter hv-pop"><div class="hv-bar"><i style="width:{visual["from"]}%"></i></div>'
                    f'<b class="hv-val">{visual["from"]}{esc(visual.get("suffix", ""))}</b></div>')
        sign = visual.get("sign", "vs" if kind == "versus" else "→")
        items = [visual["left"], visual["right"]] if kind == "versus" else visual["items"]
        # etykieta, która powtarza słowo z hooka, to drugi raz ten sam tekst — wtedy
        # wypadają wszystkie (pół schematu z podpisem, pół bez wygląda na błąd)
        if any({norm(w) for w in it.get("label", "").split()} & self.hook_words for it in items):
            items = [dict(it, label="") for it in items]
        joiner = f'<span class="hv-sign hv-pop">{esc(sign)}</span>'
        return '<div class="hv">' + joiner.join(self.hook_item(it) for it in items) + '</div>'

    def hook_item(self, item):
        if item.get("art"):
            self.media[f'{item["art"]}.png'] = PROJECT / "assets" / "hook-art" / f'{item["art"]}.png'
            pic = f'<img class="hv-img" src="media/{item["art"]}.png" alt="">'
        else:
            pic = f'<span class="hv-logo">{logo(item["logo"], 150, LOGO_COLORS.get(item["logo"]))}</span>'
        label = (f'<span class="hv-label{" acc" if item.get("accent") else ""}{" strike" if item.get("strike") else ""}">'
                 f'{esc(item["label"])}</span>') if item.get("label") else ""
        return f'<div class="hv-item hv-pop">{pic}{label}</div>'

    def hook_visual_js(self, visual, end):
        """Licznik dobiega do wartości docelowej w pierwszej połowie hooka."""
        if not visual or visual["kind"] != "meter":
            return []
        a, b, suffix = visual["from"], visual["to"], visual.get("suffix", "")
        run = self.q(min(2.0, end / 2))
        return [f'tl.to("#ID .hv-bar i",{{width:"{b}%",duration:{run},ease:"power2.inOut"}},0.6);',
                f'(function(){{var o={{v:{a}}},el=document.querySelector("#ID .hv-val");'
                f'tl.to(o,{{v:{b},duration:{run},ease:"power2.inOut",onUpdate:function(){{el.textContent=Math.round(o.v)+"{suffix}";}}}},0.6);}})();']

    def sentence_times(self, parts, start, end):
        """Kiedy pokazać kolejne zdanie: gdy pada jego pierwsze słowo; gdy go nie słychać
        (tekst przepisany inaczej niż mowa), podział proporcjonalny do długości."""
        total = sum(len(p) for p in parts)
        times, done = [start], 0
        for prev, part in zip(parts, parts[1:]):
            done += len(prev)
            guess = start + (end - start) * done / total
            try:
                spoken = self.clock.at(norm(part.split()[0].lstrip("*")), floor=times[-1] + 0.6)
            except SystemExit:
                spoken = None
            ok = spoken is not None and times[-1] + 0.8 <= spoken <= end - 0.8
            times.append(spoken - 0.05 if ok else guess)
        return times + [end]

    def captions(self):
        if not self.vertical:
            return
        lines, cur = [], []
        for w in self.words:
            text = " ".join(x["word"] for x in cur + [w])
            if cur and (len(text) > 26 or w["start"] - cur[-1]["end"] > 0.6):
                lines.append(cur)
                cur = []
            cur.append(w)
            if re.search(r"[.?!]$", w["word"]):
                lines.append(cur)
                cur = []
        if cur:
            lines.append(cur)
        blocked = self.caption_blocks(lines)
        for i, line in enumerate(lines):
            start = self.q(line[0]["start"] - 0.05)
            end = self.q(lines[i + 1][0]["start"] - 0.05) if i + 1 < len(lines) else self.q(min(line[-1]["end"] + 0.6, self.clip_len))
            end = min(end, self.q(line[-1]["end"] + 1.2))
            for a, b in blocked:
                if a - 0.05 <= start < b:
                    start = b
                elif start < a < end:
                    end = a
            # granica układu ekran-góra / MK-dół: napis nie przechodzi z szwu na twarz (i odwrotnie)
            seam = any(a - 0.05 <= start < b for a, b in self.split_windows)
            for a, b in self.split_windows:
                if seam and a - 0.05 <= start < b:
                    end = min(end, b)
                elif not seam and start < a < end:
                    end = a
            if end - start < 0.3:
                continue
            cid = self.uid("cap")
            spans = "".join(f'<span class="cw" id="{cid}-{k}">{esc(w["word"])}</span> ' for k, w in enumerate(line))
            self.html.append(f'<div class="cap clip{" seam" if seam else ""}" id="{cid}" data-start="{start}" data-duration="{round(end - start, 4)}" '
                             f'data-track-index="6"><div class="cap-in">{spans}</div></div>')
            for k, w in enumerate(line):
                self.js.append(f'tl.set("#{cid}-{k}",{{color:"{self.pal["accent"]}"}},{self.q(w["start"])});')

    def caption_blocks(self, lines):
        """Kiedy napisów nie ma: pod hookiem, pod planszą i pod kartą, która powtarza wypowiedź."""
        blocked = [(0.0, self.hook_end)] if self.hook_end else []
        blocked += self.slates
        for a, b, text in self.cards:
            # karta tematu wisi kilkanaście sekund i zawsze dzieli z mową jakieś słowo — z flagą
            # "captions_over_topic" nie chowa napisów (ona nie powtarza wypowiedzi, tylko nazywa temat)
            if self.board.get("captions_over_topic") and (a, b) in self.topic_cards:
                continue
            said = {norm(w["word"]) for line in lines for w in line if a <= w["start"] < b}
            shown = {norm(w) for w in text.split()}
            if {w for w in said & shown if len(w) >= 4}:
                blocked.append((a, b))
        return sorted(blocked)

    def cta_chip(self):
        if self.fmt not in AD_FORMATS:
            return
        cta = self.board.get("cta", {})
        text = cta.get("chip", self.brand["web"])
        # dwa okna zamiast stałej obecności: po hooku i na finiszu
        first = self.q(max(5.0, self.hook_end + 3.0))
        last = self.q(max(first + 5.5, self.clip_len - 6.0))
        windows = [(first, min(first + 5.0, last)), (last, self.clip_len)] if last - first > 6 else [(first, self.clip_len)]
        # końcówka po „·” przewija miejscowości i kończy na adresie strony
        prefix = text.split(" · ")[0]
        cycle = cta.get("chip_cycle", self.brand["places"] + [self.brand["web"]])
        for a, b in windows:
            if b - a < 1.0:
                continue
            cid = self.uid("chip")
            words = "".join(f'<span class="chip-w" data-i="{i}">{esc(w)}</span>' for i, w in enumerate(cycle))
            self.html.append(f'<div class="cta-chip clip" id="{cid}" data-start="{a}" '
                             f'data-duration="{self.q(b - a)}" data-track-index="5">'
                             f'<span class="chip-dot"></span>{esc(prefix)} ·<span class="chip-cycle">{words}</span></div>')
            self.js.append(f'tl.fromTo("#{cid}",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.35,ease:"power3.out"}},{a});')
            step = min(1.1, (b - a - 0.4) / len(cycle))
            for i in range(len(cycle)):
                t = self.q(a + 0.2 + i * step)
                self.js.append(f'tl.fromTo("#{cid} .chip-w[data-i=\'{i}\']",{{opacity:0,y:18}},{{opacity:1,y:0,duration:0.22,ease:"power2.out"}},{t});')
                if i < len(cycle) - 1:
                    self.js.append(f'tl.to("#{cid} .chip-w[data-i=\'{i}\']",{{opacity:0,y:-18,duration:0.2,ease:"power2.in"}},{self.q(t + step - 0.2)});')

    def end_title(self, text):
        return f'<div class="end-title" style="font-size:{fit(text, 900, 124, 3, 72)}px">{glue_short_words(self.words_html(text))}</div>'

    def endcard(self):
        if not self.end_len:
            return
        cta = self.board.get("cta", {})
        start = self.clip_len
        cid = self.uid("end")
        if self.fmt == "youtube":
            body = f'<div class="end-sub end-tag">{esc(self.brand["tagline"])} · {esc(self.brand["web"])}</div>'
        elif self.fmt == "feed":
            # zajawka: zaproszenie do pełnego odcinka z oryginalnym logo YouTube
            body = (f'<div class="end-yt">{logo("youtube", 120, "#FF0000")}<span>Cały odcinek na YouTube</span></div>'
                    + self.end_title(self.board.get("episode_title", "Obejrzyj cały odcinek")) +
                    f'<div class="end-sub">kanał Mateusz Kozłowski · oszczędzaj w firmie z AI</div>')
        elif self.fmt in AD_FORMATS:
            lines = cta.get("ad", {})
            body = (f'<div class="end-kicker">{esc(lines.get("kicker", "Bezpłatna konsultacja"))}</div>'
                    + self.end_title(lines.get("title", "Przyjadę do Twojej firmy")) +
                    f'<div class="end-sub">{esc(lines.get("sub", "Słupsk · Pomorze · Zachodniopomorskie"))}</div>'
                    f'<div class="end-btn">{esc(lines.get("button", self.brand["web"]))}</div>'
                    + (f'<div class="end-phone">tel. {esc(self.brand["phone"])}</div>' if SHOW_PHONE else ""))
        elif self.fmt == "reels" and self.board.get("endcard_youtube"):
            # 03.12 (MK, FB: najlepiej klikają się rolki z planszą „Zobacz cały odcinek na YouTube”) — rolka z odcinka
            # kończy się zaproszeniem do pełnego odcinka, wzór planszy zajawki 4:5 (logo YouTube + opis + kanał)
            yt = self.board["endcard_youtube"] if isinstance(self.board["endcard_youtube"], dict) else {}
            body = (f'<div class="end-yt end-yt-big">{logo("youtube", 132, "#FF0000")}</div>'
                    + self.end_title(yt.get("title", "Zobacz cały odcinek *na YouTube"))
                    + (f'<div class="end-sub end-ep">{esc(yt["sub"])}</div>' if yt.get("sub") else "")
                    + f'<div class="end-sub">kanał Mateusz Kozłowski · oszczędzaj w firmie z AI</div>')
        else:
            lines = cta.get("reels", {})
            if not lines or "komentarz" in (lines.get("title", "") + lines.get("kicker", "")).lower():
                lines = REELS_CTA[board_brand(self.board, self.clip)]
                # wiersz o YouTube z storyboardu — rolka nagrana osobno nie ma „całego case study” na kanale
                lines = dict(lines, youtube=cta.get("youtube", lines.get("youtube")))
                body = (f'<div class="end-kicker">{esc(lines["kicker"])}</div>' + self.end_title(lines["title"])
                        + ('<div class="end-checks">' + "".join(f'<span><b>✓</b>{esc(c)}</span>' for c in lines.get("checks", [])) + '</div>'
                           if lines.get("checks") else "")
                        + f'<div class="end-btn">{esc(self.brand["web"])}</div>'
                        + (f'<div class="end-phone">tel. {esc(self.brand["phone"])}</div>' if SHOW_PHONE else "")
                        + (f'<div class="end-yt end-yt-small">{logo("youtube", 64, "#FF0000")}<span>{esc(lines["youtube"])}</span></div>'
                           if lines.get("youtube") else ""))
            else:
                body = (f'<div class="end-kicker">{esc(lines.get("kicker", "Chcesz to u siebie?"))}</div>'
                        + self.end_title(lines["title"]) +
                        f'<div class="end-sub">{esc(lines.get("sub", ""))}</div>')
        cutout = ""
        if self.brand.get("cutout"):
            # sylwetka z ratuszem jak na aislupsk.pl — prawdziwe zdjęcie, nie AI
            self.media[self.brand["cutout"]] = BRAND / "aislupsk" / self.brand["cutout"]
            cutout = f'<img class="end-cutout" src="media/{self.brand["cutout"]}" alt="">'
        self.html.append(f'<div class="endcard clip{" end-cut" if cutout else ""}" id="{cid}" data-start="{self.q(start)}" data-duration="{self.q(self.end_len)}" '
                         f'data-track-index="7"><div class="end-grid"></div>{cutout}<div class="end-stack">'
                         f'<div class="end-mark">{self.brand_mark()}</div><div class="end-body">{body}</div></div></div>')
        self.js.append(f'tl.fromTo("#{cid} .end-mark",{{opacity:0,scale:0.9}},{{opacity:1,scale:1,duration:0.6,ease:"power3.out"}},{self.q(start)});')
        self.js.append(f'tl.fromTo("#{cid} .end-body > *",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.45,stagger:0.12,ease:"power3.out"}},{self.q(start + 0.1)});')
        if self.fmt in AD_FORMATS + ("reels",):
            self.js.append(f'tl.fromTo("#{cid} .end-btn",{{scale:1}},{{scale:1.05,duration:0.5,yoyo:true,repeat:3,ease:"sine.inOut"}},{self.q(start + 0.9)});')

    def yt_badge(self):
        """Zajawka: znaczek „Cały odcinek na YouTube” od końca hooka do planszy końcowej.
        Rolka z `yt_bar` (03.12): pasek „Zobacz cały odcinek na YouTube” od słowa `at` do planszy końcowej,
        nad dolną strefą zakazaną i ponad ekranami pełnoekranowymi."""
        bar = self.board.get("yt_bar") if self.fmt == "reels" else None
        if bar:
            start = self.q(self.clock.at(bar["at"], floor=0))
            cid = self.uid("ytbar")
            self.html.append(f'<div class="yt-bar clip" id="{cid}" data-start="{start}" data-duration="{self.q(self.clip_len - start)}" data-track-index="8">'
                             f'{logo("youtube", 46, "#FF0000")}<span>{esc(bar.get("text", "Zobacz cały odcinek na YouTube"))}</span></div>')
            self.js.append(f'tl.fromTo("#{cid}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.45,ease:"power3.out"}},{start});')
            return
        if self.fmt != "feed":
            return
        start = self.q(max(self.hook_end or 0, 1.0) + 0.3)
        cid = self.uid("yt")
        self.html.append(f'<div class="yt-badge clip" id="{cid}" data-start="{start}" data-duration="{self.q(self.clip_len - start)}" data-track-index="5">'
                         f'{logo("youtube", 34, "#FF0000")}<span>Cały odcinek na YouTube</span></div>')
        self.js.append(f'tl.fromTo("#{cid}",{{opacity:0,y:-14}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{start});')

    def lower_third(self):
        # 22.11 (MK): odcinek otwiera teraz przedstawienie — podpis „Mateusz Kozłowski” na starcie odcinka jest dublem
        # i wchodził na podpis przebitki i tytuł
        if self.fmt != "youtube" or self.board.get("lower_third") is False or self.clip.get("kind") == "episode":
            return
        cid = self.uid("lt")
        self.html.append(f'<div class="lower-third clip" id="{cid}" data-start="0.6" data-duration="4.2" data-track-index="5">'
                         f'<b>Mateusz Kozłowski</b><span>{esc(self.brand["mark"])} · {esc(self.brand["tagline"])}</span></div>')
        self.js.append(f'tl.fromTo("#{cid}",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.5,ease:"power3.out"}},0.6);')
        self.js.append(f'tl.to("#{cid}",{{opacity:0,duration:0.3}},4.5);')

    def intro(self):
        """Pion: pod hookiem twarz na całym ekranie, potem odjazd i wjazd dolnego panelu."""
        if not (self.vertical and self.hook_end):
            return
        g, t = self.geo, self.q(self.hook_end - 0.1)
        self.js.insert(0, f'tl.set("#video-wrap",{{height:{g["h"]}}},0);tl.set("#panel",{{y:{g["h"] - g["face_h"]}}},0);')
        self.js.append(f'tl.to("#video-wrap",{{height:{g["face_h"]},duration:0.7,ease:"power3.inOut"}},{t});')
        self.js.append(f'tl.to("#panel",{{y:0,duration:0.7,ease:"power3.inOut"}},{t});')

    def zooms(self):
        """Ruch kamery na twarzy: plan zmienia się skokiem na każdej sklejce (maskuje
        wycięte pauzy) i co kilka zdań, a między cięciami obraz powoli dryfuje.
        Pod hookiem mniejsze skoki — twarz na pełnym ekranie jest już mocno powiększona."""
        splices = [t / self.tempo for t in json.load(open(self.splices_file))] if self.splices_file.exists() else []
        marks = [(t, "cut") for t in splices if 0.3 < t < self.clip_len - 0.3]
        last = 0.0
        for prev, w in zip(self.words, self.words[1:]):
            if w["start"] - last >= 3.0 and re.search(r"[.?!]$", prev["word"]):
                marks.append((w["start"] - 0.04, "sentence"))
                last = w["start"]
        if self.hook_end:
            marks.append((self.hook_end - 0.1, "hook"))
        marks.sort()
        bounds = [(0.0, "start")]
        for t, kind in marks:
            # 08.12 (o14-b3): dwie sklejki 0,73 s od siebie — łączenie zabierało zmianę planu pierwszej i zostawał
            # widoczny skok głowy. Każda sklejka musi być zakryta, więc sklejka po sklejce łączy się dopiero < 0,6 s.
            # 14.12 (ep-vacuactiv): trzy pary sklejek 0,50–0,56 s od siebie (środek = potrzebne słowo) zostawały bez
            # zmiany planu przy 0,6 — próg 0,45 (= qa_review.ZOOM_GAP); krótszy kawałek dostaje własny plan na mgnienie.
            gap = 0.45 if kind == "cut" and bounds[-1][1] == "cut" else 0.9
            if t - bounds[-1][0] < gap:
                if kind in ("cut", "hook"):        # sklejka i koniec hooka mają pierwszeństwo
                    bounds[-1] = (max(t, bounds[-1][0]), kind) if bounds[-1][1] != "start" else bounds[-1]
                continue
            bounds.append((t, kind))
        bounds.append((self.clip_len, "end"))
        # 16:9: pełny kadr źródła pokazuje brzeg monitora i kable z lewej (Mateusz 10.10:
        # „nie może tego być w ogóle”) — baza +10%, środek przybliżenia na twarzy
        base = 1.0 if self.vertical else 1.10
        FACE_ZOOM = "#face-zoom,.split-fz"   # twarz w układzie ekran-góra / MK-dół też maskuje sklejki zmianą planu
        self.js.append(f'tl.set("{FACE_ZOOM}",{{scale:{base}}},0);')
        close = False
        for (t0, kind), (t1, _) in zip(bounds, bounds[1:]):
            t0, t1 = self.q(t0), self.q(t1)
            in_hook = self.hook_end and t0 < self.hook_end - 0.2
            close = not close if kind != "start" else False
            # 17.12 (ch-vacu-2 bez błysków): `"hook_zoom"` w storyboardzie — mocniejsza zmiana planu pod hookiem,
            # gdy sklejka w hooku nie ma już przejścia, które ją zasłaniało
            near = self.board.get("hook_zoom", 1.06) if in_hook else 1.13
            scale = round(base * (near if close else 1.0), 3)
            span = round(t1 - t0 - 0.04, 3)
            if span <= 0.1:
                continue
            if kind == "hook":   # odjazd razem z wjazdem panelu, potem dryf
                scale, close = base, False
                self.js.append(f'tl.to("{FACE_ZOOM}",{{scale:{base},duration:0.7,ease:"power3.inOut"}},{t0});')
                if span > 0.8:
                    self.js.append(f'tl.to("{FACE_ZOOM}",{{scale:{round(base * 1.03, 3)},duration:{round(span - 0.72, 3)},ease:"none"}},{self.q(t0 + 0.72)});')
                continue
            self.js.append(f'tl.fromTo("#face-zoom",{{scale:{scale}}},{{scale:{round(scale + 0.03, 3)},duration:{span},ease:"none"}},{t0});')
            # 10.12 B3 (o14-s3): w dolnej ramce split 13% nie maskowało skoku głowy — tam plan zmienia się mocniej (1,24×)
            split_scale = 1.24 if close else 1.0
            self.js.append(f'tl.fromTo(".split-fz",{{scale:{split_scale}}},{{scale:{round(split_scale + 0.03, 3)},duration:{span},ease:"none"}},{t0});')

    def fill_panel_gaps(self):
        """Pion: w lukach między kartami panel nie stoi pusty — wraca karta tematu."""
        topic = self.board.get("topic")
        if not self.vertical or not topic:
            return
        busy = sorted(self.panel_busy)
        cursor, gaps = self.panel_from(), []
        for a, b in busy + [(self.clip_len, self.clip_len)]:
            if a - cursor >= 1.5:
                gaps.append((cursor, a))
            cursor = max(cursor, b)
        for a, b in gaps:
            self.card_title(dict(topic, zone="panel"), a + (0.05 if a else 0.0), b)
            self.topic_cards.add(self.cards[-1][:2])

    def panel_from(self):
        return self.hook_end + 0.5 if self.vertical and self.hook_end else 0.0

    def default_zone(self):
        return "panel" if self.vertical else "side"

    def words_html(self, text, accent=()):
        out = []
        for word in tokens(text):
            cls = "w acc" if norm(word) in [norm(a) for a in accent] or word.startswith("*") else "w"
            # Plus Jakarta 800 zostawia dziurę przed kropką/przecinkiem („zamówienia .”) — znak
            # końcowy w osobnym spanie z ujemnym marginesem, jak w szablonach reklam
            core, mark = re.match(r"^(.*?)([.,?!:;…]*)$", esc(word.lstrip("*"))).groups()
            mark = f'<span class="pn">{mark}</span>' if mark and core else mark
            out.append(f'<span class="{cls}">{core}{mark}</span>')
        return " ".join(out)

    # ── składanie ───────────────────────────────────────────────────────────
    def build(self):
        self.sfx_cues = []   # (s, typ planszy, styl) — pod efekty dźwiękowe (sfx_plan)
        hook = self.board.get("hook")
        self.cover_end = self.board.get("cover", {}).get("dur", 2.2) if self.board.get("cover") else 0.0
        if self.poster_mode():
            self.cover_end = 0.0
        if hook and self.fmt != "youtube":
            self.hook_end = max(self.clock.at(hook.get("until", 3.0), floor=0), self.cover_end + 2.5)
            if self.hook_end > 4.0 * max(2, len(sentences(hook["text"]))):   # ~4 s na zdanie
                print(f"  ⚠ hook trwa {self.hook_end:.1f} s — skróć `until`")
            elif self.hook_end < 2.5:   # po wycięciu „yyy” kotwica potrafi wypaść za wcześnie
                print(f"  ⚠ hook trwa tylko {self.hook_end:.1f} s — przesuń `until`")
        self.base()
        self.cover()
        for ev in self.board["events"]:
            if self.fmt in ev.get("skip", []):
                continue
            start = self.clock.at(ev["at"], floor=ev["floor"] / self.tempo if "floor" in ev else self.clock.cursor)
            self.clock.cursor = start
            end = self.clock.at(ev["until"], base=start) if "until" in ev else start + ev.get("dur", 3.0)
            end = min(end, self.clip_len)
            if end - start < 0.5:
                raise SystemExit(f"zdarzenie {ev['type']} @ {ev['at']}: {start:.2f}–{end:.2f} — za krótkie")
            if self.poster_mode() and start < self.hook_end and not ev.get("under_poster"):
                # plakat pierwszego ekranu nie ustępuje nikomu — to on ma zatrzymać przewijanie;
                # wyjątek `under_poster`: przebitka W RAMCE twarzy pod plakatem (MK 03.12: magnesy w koszu od 1. klatki)
                start = self.hook_end
                if end - start < 0.8:
                    print(f"  ⚠ {ev['type']} @ {ev['at']} pominięte — mieściło się pod plakatem")
                    continue
            if ev["type"] not in ("broll", "logos", "slate", "mockup", "beat", "split") and ev.get("zone", self.default_zone()) == "panel":
                start = max(start, self.panel_from())   # panel wjeżdża dopiero po hooku
                if end - start < 0.8:
                    continue
            # 16:9 ma kilka układów: panel boczny (700 px), pasek dolny na twarzy (1000 px).
            # Tytuł/cytat bez wskazanej strefy losuje układ (powtarzalnie, ziarno = klip),
            # żeby odcinek nie jechał w kółko tym samym (Mateusz 10.10: „nie raz losowo”)
            if not self.vertical and ev["type"] in ("title", "quote") and "zone" not in ev:
                ev = dict(ev, zone=self.pick_zone())
            self.card_w = 1000 if ev.get("zone") == "lower" else (888 if self.vertical else 700)
            self.sfx_cues.append((round(start, 3), ev["type"], ev.get("style") or ev.get("name") or ""))
            self.next_enter = ev.get("enter", "auto" if self.vertical or self.board.get("enters") == "auto" else None)
            self.next_bg, self.last_enter = ev.get("bg"), None
            getattr(self, "broll" if ev["type"] == "broll" else f"card_{ev['type']}")(ev, start, end)
            self.next_enter = None
        self.fill_panel_gaps()
        self.emit_side_windows()
        self.intro()
        self.zooms()
        self.hook()
        self.captions()
        self.cta_chip()
        self.yt_badge()
        self.lower_third()
        self.endcard()
        return self.document()

    def document(self):
        g, p = self.geo, self.pal
        from mockups import MOCKUP_STYLE
        css = (BRAND / "fonts" / "fonts.css").read_text() + logos_css() + STYLE.format(
            W=g["w"], H=g["h"], FH=g["face_h"], SW=900 if self.vertical else 1500, EL=640 if self.vertical else 1000, ST=282 if self.vertical else 330, SF=110 if self.vertical else 120, LBL=404 if self.vertical else 60, PH=g["h"] - g["face_h"], CHIP=g["face_h"] - 250, CUT=760 if self.vertical else 900, **p,
            V="1" if self.vertical else "0") + MOCKUP_STYLE.format(**self.mock_pal, screen_accent=self.pal["accent"], screen_glow=self.pal.get("accent_glow", "rgba(47,211,160,.35)"))
        cls = ("fmt-v" if self.vertical else "fmt-h") + f" fmt-{self.fmt} pal-{self.palette_key}"
        if self.geo["h"] == 1350:
            cls += " fmt-45"   # wspólny układ niskiego pionu 4:5 (feed, ad45)
        return (f'<!doctype html><html lang="pl"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width={g["w"]}, height={g["h"]}"><style>{css}</style></head>'
                f'<body><div id="root" class="{cls}" data-composition-id="pack" data-start="0" data-width="{g["w"]}" '
                f'data-height="{g["h"]}" data-duration="{self.total}">{"".join(self.html).replace("<!--VOICE-BACKDROP-->", "").replace("<!--BROLL-->", ('<div class="voice-backdrop"><div class="end-grid"></div></div>' if self.board.get("voice_only") else "") + "".join(self.broll_html))}</div>'
                f'<script src="vendor/gsap.min.js"></script><script>'
                f'var tl=gsap.timeline({{paused:true}});{"".join(self.js)}window.__timelines["pack"]=tl;</script></body></html>')


STYLE = """
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden;background:{bg};color:{text};font-family:'{font}',sans-serif;-webkit-font-smoothing:antialiased}}
#root{{position:relative;width:100%;height:100%;overflow:hidden;background:{bg}}}
#video-wrap{{position:absolute;overflow:hidden;background:#000;z-index:1}}
#face-zoom{{position:absolute;inset:0}}
#video-wrap video,#video-wrap .broll-still{{width:100%;height:100%;object-fit:cover;display:block}}
.face-fade{{position:absolute;left:0;right:0;bottom:0;height:260px;background:linear-gradient(180deg,rgba(0,0,0,0),{bg})}}
#panel{{position:absolute;left:0;width:{W}px;background:{bg};overflow:hidden;z-index:2}}
.panel-grid{{position:absolute;inset:0;background-image:linear-gradient({grid} 1px,transparent 1px),linear-gradient(90deg,{grid} 1px,transparent 1px);background-size:54px 54px}}
.panel-rule{{position:absolute;left:0;top:0;height:6px;width:100%;background:{accent}}}
.brand-mark{{position:absolute;right:40px;top:236px;padding:10px 16px;border-radius:14px;background:rgba(0,0,0,.6)}}
.mark-img{{height:44px;display:block}}
.mark-text{{font-size:30px;font-weight:700;letter-spacing:.02em;color:{text}}}
.mark-text b{{color:{accent}}}
#side-plate{{position:absolute;right:0;top:0;width:800px;height:{H}px;background:{bg};border-left:6px solid {accent};z-index:2}}

.card-host{{position:absolute;pointer-events:none;z-index:3;overflow:hidden}}
.brand-mark,.cta-chip,.lower-third{{z-index:5}} .cap,.hook,.ai-label,.poster-scrim,.poster{{z-index:6}} .endcard{{z-index:9}}
.zone-panel{{left:44px;right:132px;top:{FH}px;height:500px;padding-top:46px}}
.zone-side{{right:40px;top:90px;width:700px;height:900px;display:flex;align-items:center}}
.zone-full{{inset:0}}
.callout{{font-weight:900;line-height:.92;letter-spacing:-.03em;text-transform:uppercase;color:{text};text-align:center;font-style:{heading_style}}}
.callout .w{{display:block}} .callout .acc{{color:{accent}}}
.fmt-45 .hook{{bottom:90px}} .fmt-45 .hv{{min-height:170px}} .fmt-45 .hv-img,.fmt-45 .hv-logo{{width:170px;height:170px}}
.yt-badge{{position:absolute;left:32px;top:32px;display:flex;align-items:center;gap:12px;padding:10px 18px 10px 14px;border-radius:40px;background:rgba(0,0,0,.72);color:#fff;font-size:26px;font-weight:700;z-index:6}}
.end-yt{{display:flex;align-items:center;gap:22px;font-size:40px;font-weight:800;color:{text}}}
.end-checks{{display:flex;flex-wrap:wrap;gap:10px 30px;font-size:36px;font-weight:700}} .end-checks b{{color:{accent};margin-right:10px}}
.yt-bar{{position:absolute;left:50%;top:1556px;transform:translateX(-50%);display:flex;align-items:center;gap:16px;padding:14px 30px 14px 22px;border-radius:48px;background:rgba(0,0,0,.82);border:2px solid rgba(255,255,255,.18);color:#fff;font-size:36px;font-weight:800;white-space:nowrap;z-index:8}}
.end-yt-big{{margin-bottom:-10px}} .end-ep{{font-size:38px;font-weight:700}}
.end-yt-small{{font-size:30px;gap:16px;margin-top:22px;font-weight:700;opacity:.92}}
.flash{{position:absolute;inset:0;background:#fff;opacity:0;z-index:10;pointer-events:none}}
.slate-bg{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.fx-swipe{{position:absolute;inset:0;z-index:10;pointer-events:none;overflow:hidden}} .fx-swipe i{{position:absolute;top:-20%;bottom:-20%;left:0;width:40%;background:linear-gradient(90deg,transparent,{accent} 30%,{accent} 70%,transparent);transform:skewX(-14deg);box-shadow:0 0 120px {accent}}}
.fx-bars{{position:absolute;inset:0;z-index:10;pointer-events:none;overflow:hidden}} .fx-bars i{{position:absolute;top:0;width:20.5%;height:100%;background:{accent}}} .fx-bars i:nth-child(even){{background:{panel}}}
.fx-glitch{{position:absolute;inset:0;z-index:10;pointer-events:none;mix-blend-mode:screen}} .fx-glitch i{{position:absolute;left:0;right:0;opacity:0}}
.fx-glitch i:nth-child(1){{top:12%;height:9%;background:{accent}}} .fx-glitch i:nth-child(2){{top:47%;height:5%;background:{accent2}}} .fx-glitch i:nth-child(3){{top:71%;height:12%;background:{accent}}}
.bt-count{{position:relative;display:flex;align-items:center;justify-content:center}} .bt-count svg{{position:absolute;inset:0;transform:rotate(-90deg)}}
.bt-track{{fill:none;stroke:{line};stroke-width:3}} .bt-ring{{fill:none;stroke:{accent};stroke-width:3.4;stroke-linecap:round;stroke-dasharray:100;stroke-dashoffset:100;filter:drop-shadow(0 0 6px {accent})}}
.broll-full{{position:absolute;inset:0;z-index:7;background:#000}} .broll-full video{{width:100%;height:100%;object-fit:cover}}
.split{{position:absolute;inset:0;z-index:7;background:{bg}}}
.split-top{{position:absolute;left:0;right:0;top:0;height:190px;display:flex;align-items:flex-end;gap:18px;padding:0 40px 14px}}
.split-live{{display:flex;align-items:center;gap:12px;font-size:28px;font-weight:800;text-transform:uppercase;letter-spacing:.06em;padding:10px 20px;border-radius:30px;background:{accent};color:{on_accent};white-space:nowrap;flex:none}}
.split-live i{{width:14px;height:14px;border-radius:50%;background:#E5484D;box-shadow:0 0 0 4px rgba(229,72,77,.35)}}
.split-kicker{{font-family:'{mono}',sans-serif;font-size:28px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:{muted};padding-bottom:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}}
.split-screen{{position:absolute;left:0;top:190px;width:1080px;height:810px;overflow:hidden;background:#fff;border-top:6px solid {accent};border-bottom:6px solid {accent}}}
.split-screen video{{width:100%;height:100%;object-fit:cover;display:block}}
.split-face{{position:absolute;left:0;top:1100px;width:1080px;height:820px;overflow:hidden;background:#000}}
.split-fz{{position:absolute;inset:0;transform-origin:50% 40%}}
.split-fz video{{width:100%;height:100%;object-fit:cover;display:block;transform:scale(1.3);transform-origin:50% 20%}}   /* ~100 px zapasu nad głową, broda nad dolnym UI Reels */
.split-label{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);min-width:640px;padding:30px 40px;border-radius:22px;background:rgba(10,20,17,.9);border-left:10px solid {accent};opacity:0}}
.split-label .kicker{{font-family:'{mono}',sans-serif;font-size:28px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:{accent};margin-bottom:10px}}
.split-label-text{{font-size:64px;font-weight:800;line-height:1.05;color:#fff}} .split-label-text .acc{{color:{accent}}}
.cap.seam{{top:1050px;transform:translateY(-50%);z-index:8}} .cap.seam .cap-in{{font-size:46px;padding:8px 20px}}
.beat{{position:relative;width:100%;text-align:center;display:flex;flex-direction:column;align-items:center;gap:26px}}
.bt-label{{font-size:34px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:{accent}}}
.bt-main,.bt-num,.bt-l1,.bt-l3{{font-weight:900;line-height:1;letter-spacing:-.03em}}
.bt-acc,.bt-num{{color:{accent}}} .bt-l1{{color:{text}}} .bt-l2{{font-weight:700;color:{muted}}} .bt-l3{{color:{danger}}}
.bt-sub{{font-size:48px;font-weight:600;color:{muted};display:flex;gap:18px}} .bt-sub .w{{display:inline-block}}
.bt-struck{{position:relative;display:inline-block}} .bt-strike{{position:absolute;left:2.5%;right:2%;top:50%;height:.07em;margin-top:-.035em;background:{danger};border-radius:.04em;transform:rotate(-2deg) scaleX(0);transform-origin:left center}} .bt-l1,.bt-l3{{white-space:nowrap}}
.bt-num{{position:relative;filter:drop-shadow(0 0 70px {accent}55)}}
.bt-burst{{position:absolute;left:50%;top:50%;width:0;height:0}} .bt-burst i{{position:absolute;left:-7px;top:-7px;width:14px;height:14px;border-radius:50%;background:{accent};opacity:0}}
.bt-bottom{{font-size:46px;font-weight:600;color:{text}}}
.beat-slam{{align-items:flex-start;text-align:left;gap:10px}}
.bt-slam{{width:100%;height:8px;background:{danger};transform-origin:left center}}
.rv{{display:flex;flex-direction:column;align-items:center;gap:6px}} .rv-line{{font-weight:900;line-height:1.08;letter-spacing:-.03em;color:{text};white-space:nowrap}}
.rv-m{{display:inline-block;overflow:hidden;vertical-align:bottom;padding:0 .04em .06em}} .rv-w{{display:inline-block;position:relative}}
.rv-w b{{position:relative;font-weight:inherit}} .rv-acc{{color:{text}}} .rv-acc b{{padding:0 .08em}}
.rv-hl{{position:absolute;left:0;right:0;top:12%;bottom:6%;background:{accent};border-radius:.08em;transform:scaleX(0);transform-origin:left center}}
.hl-box{{position:relative;display:inline-block;padding:0 .12em}} .hl-bar{{position:absolute;left:0;right:-.1em;top:10%;bottom:4%;background:{accent};border-radius:.08em;transform:scaleX(0);transform-origin:left center}}
.hl-txt{{position:relative;color:{text}}} .hl-main,.mt-title{{white-space:nowrap}}
.mt-title{{font-weight:900;line-height:1;letter-spacing:-.03em;color:{text}}}
.mt{{position:relative;padding-top:70px}} .mt-track{{position:relative;height:72px;border-radius:36px;background:{line};overflow:hidden}}
.mt-fill{{position:absolute;left:0;top:0;bottom:0;width:0;background:{accent}}} .mt-over{{position:absolute;top:0;bottom:0;width:0;background:{accent2}}}
.mt-limit{{position:absolute;top:0;bottom:-14px;width:0;border-left:5px dashed {text}}} .mt-limit span{{position:absolute;right:16px;white-space:nowrap;top:4px;text-align:right;font-family:'{mono}',sans-serif;font-size:30px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:{muted}}}
.mt-val{{margin-top:22px;font-size:130px;font-weight:900;color:{accent};letter-spacing:-.03em}}
.tl-title{{font-weight:900;line-height:1.05;letter-spacing:-.03em;color:{text};max-width:960px}} .tl-title .w{{display:inline-block}} .tl-title .acc{{color:{accent}}}
.tl{{position:relative;height:300px;margin-top:40px}} .tl-line{{position:absolute;left:0;right:0;top:150px;height:8px;margin-top:-4px;border-radius:4px;background:{muted};transform:scaleX(0);transform-origin:left center}}
.tl-stop{{position:absolute;top:150px;width:0}} .tl-stop i{{position:absolute;left:-18px;top:-18px;width:36px;height:36px;border-radius:50%;background:{bg};border:7px solid {muted};box-sizing:border-box}}
.tl-stop span{{position:absolute;left:-170px;width:340px;top:44px;text-align:center;font-size:46px;font-weight:700;color:{text}}}
.tl-mark{{position:absolute;top:0;width:0}} .tl-mark span{{position:absolute;left:-150px;width:300px;top:0;text-align:center;font-family:'{mono}',sans-serif;font-size:52px;font-weight:700;letter-spacing:.1em;padding:12px 0;border-radius:16px;background:{accent};color:{on_accent}}}
.tl-mark i{{position:absolute;left:-14px;top:78px;width:0;height:0;border-left:14px solid transparent;border-right:14px solid transparent;border-top:22px solid {accent}}}
.zone-lower{{left:70px;bottom:70px;width:1140px}}
.zone-lower .card{{background:{bg}F0;padding:30px 40px 34px;border-radius:26px;border-left:8px solid {accent};box-shadow:0 18px 50px rgba(0,0,0,.45)}}
.broll-head{{position:absolute;left:0;right:0;bottom:0;padding:180px 80px 70px;background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.82))}}
.broll-center{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 120px;background:radial-gradient(circle,rgba(0,0,0,.55),rgba(0,0,0,.25))}}
.broll-head .kicker,.broll-center .kicker{{display:inline-block;background:{bg}E6;padding:8px 16px;border-radius:10px;letter-spacing:.12em}}
.fmt-h .kicker{{font-size:34px;letter-spacing:.12em}}
.broll-title{{font-weight:800;line-height:1.04;letter-spacing:-.02em;color:#fff;text-shadow:0 4px 30px rgba(0,0,0,.6)}}
.broll-title .w{{display:inline-block}} .broll-title .acc{{color:{accent}}}
#video-wrap{{transform-origin:100% 100%}}
.slate.pip .slate-body{{width:1240px;margin-right:560px}}
.card{{width:100%;color:{text}}}
.fmt-v .card{{padding:0 8px}}
.series-tag{{display:inline-flex;align-items:center;font-size:22px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:{tag_text};background:{tag};border-radius:999px;padding:7px 18px;margin-bottom:16px}}
.series-tag b{{margin-right:.45em}}
.fmt-v .series-tag{{font-size:28px;padding:8px 22px}}
.slate .series-tag{{font-size:30px;margin-bottom:26px}}
.kicker{{font-family:'{mono}',sans-serif;font-size:30px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:{accent};margin-bottom:18px}}
.title{{font-size:92px;font-weight:800;line-height:1.02;letter-spacing:-.02em}}
.fmt-h .title{{font-size:76px}}
.fmt-h .msg{{font-size:32px}}
.fmt-h .li{{font-size:38px}}
.fmt-h .logo-tile{{min-width:200px}}
.title .w,.quote .w,.hook-in .w,.end-title .w{{display:inline-block}}
.acc{{color:{accent}}}
.sub{{font-size:38px;color:{muted};margin-top:20px;line-height:1.3;font-weight:500}}

.logo-row{{display:flex;gap:22px;flex-wrap:wrap}}
.logo-tile{{overflow:hidden;background:{panel};border:2px solid {line};border-radius:30px;padding:30px 26px 22px;display:flex;flex-direction:column;align-items:center;gap:16px;min-width:262px}}
.logo-tile.wide{{flex-basis:100%;width:auto;justify-content:center}}
.logo-tile span{{font-size:32px;font-weight:700;color:{text}}}
.fmt-h .logo-tile{{min-width:190px}}

.stat{{display:flex;align-items:baseline;gap:10px;font-weight:800;line-height:1}}
.stat .num{{font-size:260px;color:{accent};letter-spacing:-.04em}}
.stat .pre,.stat .suf{{font-size:84px}}

.compare{{display:flex;align-items:center;gap:22px}}
.fmt-h .compare{{flex-direction:column;align-items:stretch;gap:12px}}
.fmt-h .compare .arrow{{text-align:center;line-height:1}}
.compare .side{{flex:1;min-width:0;background:{panel};border:2px solid {line};border-radius:28px;padding:26px;display:flex;flex-direction:column;gap:6px}}
.compare .after{{border-color:{accent}}}
.compare .tag{{font-size:22px;font-weight:800;letter-spacing:.14em;color:{muted}}}
.compare .after .tag{{color:{accent}}}
.compare b{{font-size:74px;line-height:1.02;font-weight:800;overflow-wrap:normal}}
.compare .before b{{text-decoration:line-through;text-decoration-thickness:6px;text-decoration-color:transparent}}
.compare span{{font-size:26px;color:{muted}}}
.compare .arrow{{font-size:60px;color:{accent};font-weight:800}}

.list{{display:flex;flex-direction:column;gap:14px}}
.li{{display:flex;align-items:center;gap:22px;background:{panel};border:2px solid {line};border-radius:24px;padding:20px 26px;font-size:44px;font-weight:700}}
.li .n{{width:62px;height:62px;border-radius:50%;background:{raised};display:flex;align-items:center;justify-content:center;font-size:32px;flex:none}}

.phone{{background:{panel};border:2px solid {line};border-radius:34px;overflow:hidden;width:100%}}
.phone-head{{display:flex;align-items:center;gap:16px;padding:20px 28px;background:{raised};font-size:34px}}
.phone-head span{{font-size:26px;color:{muted};margin-left:auto}}
.chat{{padding:24px 26px;display:flex;flex-direction:column;gap:16px}}
.msg{{max-width:86%;padding:18px 24px;border-radius:26px;font-size:38px;line-height:1.25;font-weight:500}}
.msg.me{{align-self:flex-end;background:{accent};color:{on_accent};border-bottom-right-radius:6px}}
.msg.bot{{align-self:flex-start;background:{raised};border-bottom-left-radius:6px}}
.btns{{display:flex;gap:10px;margin-top:12px}}
.btns span{{font-size:32px;font-weight:700;padding:10px 22px;border-radius:14px;border:2px solid {accent};color:{accent}}}
.btns span:first-child{{background:{accent};color:{on_accent}}}

/* pion: panel ma 500 px — lista i czat w wersji zwartej */
.fmt-v .list{{gap:10px}}
.fmt-v .li{{padding:13px 22px;gap:18px}}
.fmt-v .li .n{{width:54px;height:54px;font-size:28px}}
.fmt-v .list.dense{{gap:7px}} .fmt-v .list.dense .li{{padding:6px 22px}} .fmt-v .list.dense .li .n{{width:46px;height:46px;font-size:24px}}
.fmt-v .phone-head{{padding:14px 24px;font-size:30px}}
.fmt-v .chat{{padding:16px 20px;gap:12px}}
.fmt-v .msg{{font-size:33px;padding:14px 20px;max-width:92%}}
.fmt-v .btns span{{font-size:28px;padding:8px 18px}}
.fmt-h .card{{padding-right:12px}}
.quote{{font-size:74px;font-weight:800;line-height:1.08;letter-spacing:-.01em}}

.broll{{position:absolute;inset:0;overflow:hidden;opacity:0;transform-origin:50% 50%}}
.broll video{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.broll-label{{position:absolute;left:40px;top:{LBL}px;font-size:34px;font-weight:700;padding:10px 18px;border-radius:12px;background:{bg};color:{text};border-left:6px solid {accent}}}

.ai-label{{position:absolute;display:flex;align-items:center;gap:12px;font-size:24px;font-weight:600;padding:10px 18px 10px 10px;border-radius:40px;background:rgba(0,0,0,.62);color:#fff}}
.ai-dot{{background:#fff;color:#000;font-weight:800;font-size:20px;padding:4px 10px;border-radius:20px}}

.hook{{position:absolute;left:44px;right:132px;bottom:430px}}
.poster-scrim{{position:absolute;left:0;right:0;bottom:0;height:62%;background:linear-gradient(180deg,rgba(0,0,0,0) 0%,{bg}C0 32%,{bg}F2 62%,{bg} 100%)}}
.poster{{position:absolute;left:44px;right:132px;bottom:290px;color:{text}}}
.fmt-45 .poster{{bottom:70px}}
.fmt-ad .poster{{bottom:700px}} .fmt-ad .poster-scrim{{height:80%}} .fmt-ad .hook{{bottom:700px}}
.fmt-ad .brand-mark{{top:290px}} .fmt-ad .zone-panel{{padding-top:26px}} .fmt-ad .zone-full{{top:200px;bottom:520px}} .fmt-ad .lower-third{{bottom:700px}}
.fmt-ad .endcard{{align-items:flex-start;padding-top:300px}} .fmt-ad .end-phone{{display:none}}
.psplit{{position:absolute;inset:0;z-index:7;background:{bg}}}
.psplit .split-top{{height:110px;align-items:center;padding:0 40px}} .ps-logos{{margin:0;gap:12px}} .ps-logos .plogo{{width:80px;height:80px;border-radius:20px}} .ps-logos .plogo img{{width:54px;height:54px}} .ps-logos .plogo.wide{{width:auto;padding:0 20px}}
.ps-screen{{position:absolute;left:0;top:110px;width:1080px;height:770px;overflow:hidden;background:#fff;border-top:6px solid {accent};border-bottom:6px solid {accent}}}
.ps-screen img{{width:100%;height:100%;object-fit:cover;display:block}}
.ps-face{{top:1170px;height:750px}} .ps-face .split-fz video{{transform:scale(1.65);transform-origin:50% 26%}}
.ps-band{{position:absolute;left:0;right:0;top:880px;height:290px;padding:0 40px;display:flex;flex-direction:column;justify-content:center;
  background:linear-gradient(180deg,{bg}E6 0%,{bg} 22%,{bg} 100%);border-top:6px solid {accent}}}
.ps-lead{{font-weight:800;line-height:1.02;color:{text};letter-spacing:-.01em;white-space:nowrap}} .ps-lead .acc{{color:{accent}}}
.ps-main{{font-weight:900;line-height:.92;color:{accent};letter-spacing:-.03em;white-space:nowrap}}
.plogos{{display:flex;gap:16px;margin:0 0 22px}}
.plogo{{width:124px;height:124px;border-radius:32px;background:{raised};display:flex;align-items:center;justify-content:center;box-shadow:0 12px 30px rgba(0,0,0,.35);border:2px solid rgba(255,255,255,.08)}}
.plogo img{{width:84px;height:84px;object-fit:contain}}
.plogo.wide{{width:auto;padding:0 30px}}
.pkicker{{font-family:'{mono}',sans-serif;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:{kicker_color};opacity:.95;white-space:nowrap;margin:2px 0 18px;line-height:1.2}}
.phead{{font-weight:800;line-height:1.08;letter-spacing:-.02em}}
.phead .w{{display:inline-block}} .nb{{display:inline-block;white-space:nowrap}}
.phead .acc{{color:{accent}}}
.pbox{{display:inline-block;white-space:nowrap;background:{box_bg};color:{box_fg};padding:0 .22em .04em;border-radius:.18em;margin:.06em 0;transform-origin:50% 50%}}
.pal-F .kicker,.pal-F .end-kicker{{color:{accent2}}}
.pal-F .slate.mock .slate-body>*:not(.series-tag){{background:#E8F0EC;color:#0E1F1A;border-radius:32px;padding:40px 44px;box-shadow:0 30px 80px rgba(0,0,0,.35)}}
.pal-F .slate.mock .kicker{{color:#B86E00}}
.pal-F .phone{{background:#FFFFFF;border-color:#D3DED9;color:#0E1F1A;box-shadow:0 24px 60px rgba(0,0,0,.35)}}
.pal-F .phone-head{{background:#EEF4F1}} .pal-F .phone-head span{{color:#5E6E68}}
.pal-F .msg.bot{{background:#EEF4F1;color:#0E1F1A}} .pal-F .msg.me{{background:#2FD3A0;color:#0E1F1A}}
.pal-F .btns span{{border-color:#14795E;color:#14795E}} .pal-F .btns span:first-child{{background:#14795E;color:#FFFFFF}}
.pal-F .pn,.pal-B .pn{{letter-spacing:0;margin-left:-.1em}}
.pal-F .pbox{{background:none;color:{accent};padding:0 .04em;position:relative;border-radius:0}}
.pal-F .pbox::after{{content:"";position:absolute;left:-3%;right:-3%;bottom:-.16em;height:.26em;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 24' preserveAspectRatio='none'%3E%3Cpath d='M4 17 C 55 7, 130 5, 196 11' stroke='%23F4A72A' stroke-width='7' fill='none' stroke-linecap='round'/%3E%3C/svg%3E") center/100% 100% no-repeat}}
.psub{{font-size:38px;font-weight:500;line-height:1.3;color:{text};opacity:.86;margin-top:22px}}
.fmt-45 .psub{{font-size:32px}}
.hook-in{{display:flex;flex-direction:column;gap:22px;font-weight:800;line-height:1.06;letter-spacing:-.02em;color:{text};background:{bg}F2;padding:30px 34px 32px;border-radius:30px;border-left:8px solid {accent};box-shadow:0 18px 50px rgba(0,0,0,.45)}}
.hook-text{{display:grid}} .hook-sent{{grid-area:1/1}}
.hv{{display:flex;align-items:center;justify-content:center;gap:26px;min-height:230px}}
.hv-item{{display:flex;flex-direction:column;align-items:center;gap:10px}}
.hv-img{{width:220px;height:220px;object-fit:contain;mix-blend-mode:lighten;-webkit-mask-image:radial-gradient(circle,#000 52%,transparent 71%);mask-image:radial-gradient(circle,#000 52%,transparent 71%)}}
.hv-logo{{display:flex;align-items:center;justify-content:center;width:220px;height:220px;border-radius:48px;background:{raised}}}
.hv-label{{font-size:38px;font-weight:800;color:{muted}}} .hv-label.acc{{color:{accent}}} .hv-label.strike{{text-decoration:line-through;text-decoration-thickness:5px}}
.hv-sign{{font-size:64px;font-weight:800;color:{accent}}}
.hv-meter{{flex-direction:column;gap:14px;align-items:stretch;width:100%}}
.hv-bar{{height:44px;border-radius:22px;background:{raised};overflow:hidden}} .hv-bar i{{display:block;height:100%;background:{accent};border-radius:22px}}
.hv-val{{font-size:120px;line-height:1;color:{accent};text-align:center}}
.hook-in .acc{{color:{accent}}}
.voice-backdrop{{position:absolute;inset:0;background:{bg}}}
.slate{{position:absolute;inset:0;background:{bg};display:flex;align-items:center;justify-content:center;z-index:7}}
.slate-body{{position:relative;width:{SW}px;display:flex;flex-direction:column;gap:10px}}
.slate-text{{font-size:{SF}px;font-weight:800;line-height:1.04;letter-spacing:-.02em}}
.slate-text .w{{display:inline-block}}
.slate-body{{align-items:center;text-align:center}}
.slate .kicker{{font-size:40px;margin-bottom:34px}}
.slate .logo-row{{gap:26px;justify-content:center;flex-wrap:wrap}}
.slate .logo-tile{{min-width:0;width:{ST}px;padding:46px 20px 32px;gap:24px}}
.slate .logo-tile span{{font-size:38px}}
.slate .sub{{margin-top:40px}}

.cap{{position:absolute;left:40px;right:40px;top:{FH}px;transform:translateY(-150px);display:flex;justify-content:center}}
.cap-in{{font-size:52px;font-weight:800;text-align:center;line-height:1.12;color:#fff;background:rgba(0,0,0,.72);padding:10px 22px;border-radius:16px}}

.cta-chip{{position:absolute;left:40px;top:{CHIP}px;display:flex;align-items:center;gap:14px;font-size:30px;font-weight:700;padding:14px 24px;border-radius:40px;background:{accent};color:{on_accent}}}
.chip-cycle{{display:inline-grid;overflow:hidden;padding:8px 0;margin:-8px 0}}
.chip-w{{grid-area:1/1;opacity:0}}
.chip-dot{{width:14px;height:14px;border-radius:50%;background:{on_accent}}}

.lower-third{{position:absolute;left:70px;bottom:80px;display:flex;flex-direction:column;gap:4px;padding:18px 28px;background:{bg};border-left:8px solid {accent};border-radius:6px}}
.lower-third b{{font-size:40px}}
.lower-third span{{font-size:26px;color:{muted}}}

.endcard{{position:absolute;inset:0;background:{bg_fill};display:flex;align-items:center;justify-content:center}}
.end-cutout{{position:absolute;right:-30px;bottom:0;width:{CUT}px;height:auto}}
.fmt-v .end-cut{{align-items:flex-start;padding-top:170px}}
.fmt-h .end-cut .end-stack{{width:56%;margin-right:38%;align-items:flex-start}}
.hook-in,.title,.end-title,.slate-text,.quote,.end-mark .mark-text{{font-style:{heading_style};word-spacing:{word_gap}}}
.end-grid{{position:absolute;inset:0;background-image:linear-gradient({grid} 1px,transparent 1px),linear-gradient(90deg,{grid} 1px,transparent 1px);background-size:60px 60px}}
.end-stack{{position:relative;width:86%;display:flex;flex-direction:column;gap:70px}}
.fmt-h .end-stack{{align-items:center;gap:40px}}
.end-mark .mark-img{{width:{EL}px;height:auto;display:block}}
.end-mark .mark-text{{font-size:130px;font-weight:800}}
.end-body{{position:relative;display:flex;flex-direction:column;gap:34px}}
.end-tag{{font-size:40px;text-align:center}}
.end-kicker{{font-family:'{mono}',sans-serif;font-size:34px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:{accent}}}
.end-title{{font-size:124px;font-weight:800;line-height:1.02;letter-spacing:-.02em}}
.end-sub{{font-size:44px;color:{muted};line-height:1.3}}
.end-btn{{align-self:flex-start;font-size:48px;font-weight:800;padding:26px 44px;border-radius:24px;background:{accent};color:{on_accent};transform-origin:left center}}
.end-phone{{font-size:40px;font-weight:700}}
"""


def face_video(clip_id, tempo):
    """Nagranie twarzy w tempie formatu: setpts + atempo (wysokość głosu bez zmian), w cache
    obok master.mp4 — odświeżane, gdy master jest nowszy (nowe cięcie albo kolor)."""
    master = LIBRARY / clip_id / "master.mp4"
    if tempo == 1.0:
        return master
    sped = master.with_name(f"master-x{tempo:.2f}.mp4")
    if not sped.exists() or sped.stat().st_mtime < master.stat().st_mtime:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master), "-filter_complex",
                        f"[0:v]setpts=PTS/{tempo}[v];[0:a]atempo={tempo}[a]", "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(sped)],
                       check=True, stdin=subprocess.DEVNULL)
    return sped


def reject_hdr(path):
    """Nagranie z iPhone'a w HLG przełącza HyperFrames na render HDR całego klipu (16 bit,
    x265 slow, kolory HDR na zwykłym telefonie) — najpierw tools/real_broll.py (SDR)."""
    if Path(path).suffix.lower() not in (".mp4", ".mov", ".m4v"):
        return
    transfer = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=color_transfer", "-of", "csv=p=0", str(path)],
                              capture_output=True, text=True).stdout
    if "arib-std-b67" in transfer or "smpte2084" in transfer:
        raise SystemExit(f"{Path(path).name}: źródło HDR ({transfer.split(',')[0].strip()}) — przekonwertuj do SDR bt709")


def stage(comp, folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "media").mkdir(exist_ok=True)
    (folder / "vendor").mkdir(exist_ok=True)
    (folder / "fonts").mkdir(exist_ok=True)
    shutil.copy(GSAP, folder / "vendor" / "gsap.min.js")
    for font in [*(BRAND / "fonts").glob("*.woff2"), *(BRAND / "fonts").glob("*.ttf")]:
        shutil.copy(font, folder / "fonts" / font.name)
    shutil.copy(BRAND / "logos" / "flowbiz-ai.png", folder / "media" / "flowbiz-ai.png")
    (folder / "index.html").write_text(comp.build())
    # błyski bazy — warstwa --anim (motion_samples.whip) liczy swoje do tego samego odstępu i limitu
    (folder / "flashes.json").write_text(json.dumps(comp.flashes))
    if comp.flashes or comp.flash_skipped:
        print(f"   błyski: {len(comp.flashes)} {comp.flashes}" + (f", pominięte (odstęp/limit): {comp.flash_skipped}" if comp.flash_skipped else ""), flush=True)
    for name, src in comp.media.items():
        reject_hdr(src)
        link = folder / "media" / name
        if link.is_symlink() or link.exists():
            link.unlink()
        os.symlink(src, link)


# 19.12: hyperframes 0.10.52 domyślnie pomija pliki spoza folderu projektu — a media/face.mp4 to dowiązanie do
# wspólnego build/library (media_link). Render ep-ai-22 wyszedł czarny i bez dźwięku, a padł dopiero na miksie
# muzyki. Bez „best-effort” niewczytane media zatrzymują render, zamiast dać czarny plik.
RENDER_FLAGS = ["--include-outside-files", "--no-best-effort"]


def hf_command(args):
    return ["npx", "-y", "hyperframes@latest", *args, *(RENDER_FLAGS if args[:1] == ["render"] else [])]


def hf(args, cwd):
    env = dict(os.environ, PATH=f"{NODE22}:{os.environ['PATH']}", PRODUCER_BROWSER_GPU_MODE="hardware")
    return subprocess.run(hf_command(args), cwd=cwd, env=env, capture_output=True, text=True)


def probe_duration(path, stream):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries",
                          "stream=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout
    # ffprobe potrafi dopisać pusty drugi wiersz/kolumnę („33.7,”) — bierzemy pierwszą liczbę
    found = re.search(r"\d+(?:\.\d+)?", out)
    return float(found.group()) if found else 0.0


# Muzyka (Mateusz 12.10: „brakuje muzyki na wejściu i cichego tła, żeby nie było pustej ciszy”).
# Poziomy względem mowy na −14 LUFS: wejście ~14 dB pod głosem, tło ~24 dB pod głosem i dodatkowo
# ściszane pod słowami (sidechain), plansza końcowa znów głośniej. Storyboard może nadpisać:
# "music": "plik.mp3" albo false; "musicOffset": 10 — start utworu (patrz music_plan); "musicGainDb": -3 — ściszenie całej ścieżki muzyki tylko w tym filmie
# (Mateusz 02.11: „muzyka 3–4% ciszej” → kierunek, nie mnożnik: ok. −3 dB, patrz pamięć prosby-o-glosnosc).
MUSIC_DIR = PROJECT / "assets" / "music"
ASSETS_DIR = PROJECT / "assets"

# ── Content ID: muzyka WYŁĄCZNIE z allowlisty (18.12.2026) ──────────────────────────────────────────────────────
# Dwa roszczenia Content ID na utwory z Pixabay: 10.11 „The Mountain” (We Are Era Music AB), 18.12 VacuActiv
# „Technology Corporate Digital…” (Jonas Blakewood) — ten drugi wszedł jako „jingiel” jingle-odcinek-startup.mp3,
# czyli ten sam utwór Pixabay pod nową nazwą. Dlatego allowlista trzyma też sha256 pliku: podmiana treści pod
# dozwoloną nazwą też kończy render błędem. Każdy plik muzyki (domyślny, ze storyboardu, jingiel, warstwa dźwięku
# rolki --anim, stopklatka i teaser odcinka) przechodzi przez require_licensed_music().
# Domyślnie muzyka generowana (ElevenLabs, MK 18.12: „myślałem, że to jest wygenerowane”); Biblioteka audio
# YouTube tylko jako zapas. Nowy utwór = nowy wpis tutaj (pochodzenie, data, sha256), nigdy plik obok.
# ADR: .ai/decisions/2026-12-18-muzyka-allowlista-content-id.md
MUSIC_ALLOWED = {   # ścieżka względem assets/: (pochodzenie, data dodania, sha256 — pierwsze 16 znaków)
    "music/tlo.mp3": ("ElevenLabs Music, wygenerowane dla MK", "2026-11-21", "81409301f4084b2e"),
    "music/tlo2.mp3": ("ElevenLabs Music, wygenerowane dla MK", "2026-11-21", "0f9eaad3b88624a8"),
    "music/jingle-2.mp3": ("ElevenLabs Music, wygenerowane dla MK", "2026-11-21", "f95831a9c05289fa"),
    "music/jingle-tlo.mp3": ("ElevenLabs Music, wygenerowane dla MK", "2026-11-21", "230580eae54ca030"),
    "music/jingle-przedstawienie.mp3": ("ElevenLabs Music, wygenerowane dla MK", "2026-11-21", "92414981f41f7663"),
    "jingle/intro-4-uruchomienie-systemu.mp3": ("Mirelo przez Higgsfield, wygenerowane (intro rolek)", "2026-12-13",
                                                "30523d6f7bf6e909"),
    "jingle/jingiel-koniec-przedstawienie.mp3": ("wycinek 2,6–6,2 s z music/jingle-przedstawienie.mp3 (ElevenLabs)",
                                                 "2026-12-18", "27210e6e03e068fe"),
    "music/simon-herody-way-back-home.mp3": ("Biblioteka audio YouTube, ZAPAS (tag kodera „Google”)", "2026-11-10",
                                             "4f2e03a6f80be32d"),
}
# Usunięte z repo 18.12 (MK: „wywal te pliki w cholerę”). Nazwy zostają, żeby błąd powiedział DLACZEGO, gdyby plik
# wrócił (także pod przedrostkiem z biblioteki ~/Repo/video-mentions/music, np. „_tez_dobre_…”).
MUSIC_BLOCKED = {
    "the-mountain-technology-562622": "Pixabay „The Mountain” — roszczenie Content ID We Are Era Music AB (10.11.2026)",
    "jonasblakewood-technology-startup-533868": "Pixabay Jonas Blakewood — roszczenie Content ID „Technology "
                                                "Corporate Digital…” na odcinku VacuActiv (18.12.2026)",
    "jingle-odcinek-startup": "to jonasblakewood-technology-startup-533868 (Pixabay) pod nazwą jingla — "
                              "roszczenie Content ID 18.12.2026",
    "jingiel-koniec-startup": "wycinek 25,2–28,8 s jonasblakewood-technology-startup-533868 (Pixabay)",
    "verclub-technology-550887": "Pixabay, brak potwierdzenia licencji bez Content ID",
    "verclub_music-technology-550887": "Pixabay, brak potwierdzenia licencji bez Content ID",
    "paulyudin-technology-tech-music-513016": "Pixabay, brak potwierdzenia licencji bez Content ID",
    "paulyudin-tutorial-technology-182513": "Pixabay, brak potwierdzenia licencji bez Content ID",
    "monume-technology-570701": "Pixabay, brak potwierdzenia licencji bez Content ID",
    "alex-morgan-jingle-podcast-intro-radio-music-583250": "Pixabay, brak potwierdzenia licencji bez Content ID",
    "atlasaudio-upbeat-corporate-578425": "Pixabay, brak potwierdzenia licencji bez Content ID",
}


class UnlicensedMusic(SystemExit):
    """Render przerwany: plik muzyki spoza allowlisty MUSIC_ALLOWED (ryzyko roszczenia Content ID)."""


def _sha256_prefix(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def require_licensed_music(path):
    """Zwraca ścieżkę, jeśli plik jest na allowliście i ma zgodną treść; inaczej kończy render czytelnym błędem."""
    path = Path(path)
    if not path.is_absolute():
        path = PROJECT / path
    stem = path.stem.lower()
    blocked = next((why for name, why in MUSIC_BLOCKED.items() if name in stem), None)
    try:
        key = path.resolve().relative_to(ASSETS_DIR.resolve()).as_posix()
    except ValueError:
        key = None
    entry = MUSIC_ALLOWED.get(key) if key else None
    if blocked or not entry:
        reason = blocked or "brak na allowliście (MUSIC_ALLOWED w tools/package.py)"
        raise UnlicensedMusic(
            f"STOP muzyka: {path.name} — {reason}.\n"
            f"Dozwolone są tylko utwory z MUSIC_ALLOWED: generowane (ElevenLabs/Mirelo) i, jako zapas, Biblioteka "
            f"audio YouTube. Zmień \"music\"/\"jingle\"/\"sound_layers\" w storyboardzie na plik z listy:\n  "
            + "\n  ".join(f"{k} — {v[0]}" for k, v in MUSIC_ALLOWED.items()))
    if not path.exists():
        raise UnlicensedMusic(f"STOP muzyka: brak pliku {key} (jest na allowliście, ale nie ma go na dysku)")
    if _sha256_prefix(path) != entry[2]:
        raise UnlicensedMusic(f"STOP muzyka: {key} ma inną treść niż na allowliście (sha256 {_sha256_prefix(path)} "
                              f"≠ {entry[2]}). Podmiana pliku pod dozwoloną nazwą = nowy utwór: dopisz go do "
                              f"MUSIC_ALLOWED z pochodzeniem i datą.")
    return path


# 10.11: The Mountain (Pixabay) → Way Back Home (Biblioteka audio YouTube); 18.12: domyślnie tło generowane (ElevenLabs).
MUSIC_DEFAULT = "tlo.mp3"
MUSIC_OFFSET = {"simon-herody-way-back-home.mp3": 17.0,   # Way Back Home: ~10 s ciszy, pełne brzmienie od ~17 s
                # 21.11 ElevenLabs (MK): cisza na starcie zmierzona silencedetect −40 dB
                "tlo.mp3": 1.4, "tlo2.mp3": 0.2, "jingle-2.mp3": 0.25, "jingle-tlo.mp3": 0.35,
                "jingle-przedstawienie.mp3": 0.0}
MUSIC_LUFS = -28.0        # poziom ścieżki muzycznej przed automatyką; 12.10 −22 → −28 (−6 dB): „za głośno, zagłusza mówienie”
MUSIC_INTRO = (2.2, 1.0)  # (do której sekundy pełne wejście, czas zejścia do tła)
MUSIC_INTRO_DB = -4.0     # 13.10 „początek mocno wjeżdża” — wejście −4 dB i narastanie 0,6 s
MUSIC_FADE_IN = 0.6
MUSIC_BED_DB = -10.0      # tło względem wejścia → ok. −32 LUFS, ~18 dB pod mową
MUSIC_OUTRO_DB = -2.0     # plansza końcowa
MUSIC_SILENCE_RAMP = 2.5  # storyboard "music_bed": false — zejście z wejścia do ciszy
# 22.11 MK: „dalej nie ma jingla” — jingle w pętli jako zwykłe tło (−18 dB pod głosem, ściszane pod słowami) ginął po 2 s.
# Storyboard "jingle": puszczony RAZ od startu wstawki, ~6 dB pod głosem i ściszany łagodnie; tło ("music") wchodzi
# dopiero, gdy jingle się kończy.
JINGLE_LUFS = -19.0
JINGLE_TAIL = 1.2         # wyciszenie końca jingla = narastanie tła


def music_plan(board, clip_len):
    track = board.get("music", MUSIC_DEFAULT)
    if not track:
        return None
    # "musicOffset": sekunda utworu na starcie — gdy film jest dłuższy niż utwór, pętla potrafi położyć planszę
    # końcową na jego naturalnym wyciszeniu (02.11: ep-8-wdrozen po wydłużeniu, plansza −45 LUFS zamiast −23)
    # przerywnik wklejany w środek odcinka: bez wejścia muzyki (od razu ciche tło, jak w odcinku)
    # i z korekcją głosu z innego mikrofonu/pomieszczenia (storyboard "voice_filter")
    return {"file": require_licensed_music(MUSIC_DIR / track), "offset": float(board.get("musicOffset", MUSIC_OFFSET.get(track, 0.0))), "clip_len": clip_len,
            "lufs": MUSIC_LUFS + float(board.get("musicGainDb", 0.0)),   # 02.11: ściszenie per film (ad-19-ra1, ad-25-e5 −3 dB)
            "intro": board.get("music_intro", True), "voice_filter": board.get("voice_filter"),
            "gain_db": board.get("music_db", 0.0), "bed": board.get("music_bed", True),
            "jingle": require_licensed_music(MUSIC_DIR / board["jingle"]) if board.get("jingle") else None,
            "jingle_offset": board.get("jingle_offset", 0.0)}   # 05.11 odcinki YouTube: −6 dB („dalej za głośno na całym filmie”)


def mix_music(raw, music, out_wav):
    """Głos z renderu + muzyka: wejście → ciche tło (ściszane pod słowami) → głośniej na planszy końcowej."""
    total = probe_duration(raw, "v:0")
    intro_end, ramp = MUSIC_INTRO
    extra = music.get("gain_db", 0.0)
    bed, outro = 10 ** ((MUSIC_BED_DB + extra) / 20), 10 ** ((MUSIC_OUTRO_DB + extra) / 20)
    if not music.get("bed", True):
        # 22.11 MK: „wycisz w trakcie odcinka” — muzyka tylko na wejściu i na planszy końcowej,
        # zejście do ciszy dłuższe, żeby nie urywało się w pół taktu
        bed, ramp = 0.0, MUSIC_SILENCE_RAMP
    intro = 10 ** ((MUSIC_INTRO_DB + extra) / 20) if music.get("intro", True) else bed
    outro = outro if music.get("intro", True) else bed   # przerywnik nie ma planszy końcowej
    outro_at = max(intro_end + ramp, music["clip_len"] - 0.3)
    gain = (f"if(lt(t,{intro_end}),{intro:.3f},if(lt(t,{intro_end + ramp}),{intro:.3f}-({intro:.3f}-{bed:.3f})*(t-{intro_end})/{ramp},"
            f"if(lt(t,{outro_at:.3f}),{bed:.3f},min({outro:.3f},{bed:.3f}+({outro:.3f}-{bed:.3f})*(t-{outro_at:.3f})/0.6))))")
    graph = (f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,aresample=48000,loudnorm=I={music.get('lufs', MUSIC_LUFS)}:TP=-3:LRA=7,"
             f"volume=eval=frame:volume='{gain}',afade=t=in:d={MUSIC_FADE_IN if music.get('intro', True) else 0.05},afade=t=out:st={max(0, total - 1.0):.3f}:d=1.0[m];"
             f"[0:a]aresample=48000,{music['voice_filter'] + ',' if music.get('voice_filter') else ''}asplit[v][key];"
             f"[m][key]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=500[md];"
             f"[v][md]amix=inputs=2:normalize=0:duration=first[a]")
    extra_in = []
    if music.get("jingle"):
        jlen = min(probe_duration(music["jingle"], "a:0") - music.get("jingle_offset", 0.0), total)
        bed_from = max(0.0, jlen - JINGLE_TAIL)
        gain = f"if(lt(t,{bed_from:.3f}),0,if(lt(t,{jlen:.3f}),{bed:.3f}*(t-{bed_from:.3f})/{JINGLE_TAIL},{bed:.3f}))"
        graph = (f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,aresample=48000,loudnorm=I={MUSIC_LUFS}:TP=-3:LRA=7,"
                 f"volume=eval=frame:volume='{gain}',afade=t=out:st={max(0, total - 1.0):.3f}:d=1.0[m];"
                 f"[2:a]aresample=48000,loudnorm=I={JINGLE_LUFS + extra}:TP=-2:LRA=9,atrim=0:{jlen:.3f},"
                 f"afade=t=out:st={bed_from:.3f}:d={JINGLE_TAIL}[j];"
                 f"[0:a]aresample=48000,{music['voice_filter'] + ',' if music.get('voice_filter') else ''}asplit=3[v][key][key2];"
                 f"[m][key]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=500[md];"
                 f"[j][key2]sidechaincompress=threshold=0.05:ratio=1.5:attack=30:release=400[jd];"
                 f"[v][md][jd]amix=inputs=3:normalize=0:duration=first[a]")
        extra_in = ["-ss", f"{music.get('jingle_offset', 0.0):.3f}", "-i", str(music["jingle"])]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-stream_loop", "-1", "-ss", f"{music['offset']:.2f}",
                    "-i", str(music["file"]), *extra_in, "-filter_complex", graph, "-map", "[a]", "-c:a", "pcm_s16le", str(out_wav)],
                   check=True)
    return out_wav


SHOW_PHONE = False   # 21.11 MK: numeru telefonu nie podajemy na planszach (zostaje flowbiz.pl)
SFX_DIR = PROJECT / "assets" / "sfx"
# 21.11 (MK: „efekty, które zwrócą uwagę”; ElevenLabs Sound Effects, płatny plan): jeden efekt na wejście planszy.
# Szczyt efektu w dBFS w surowym miksie (głos ~−2…−6 dBFS) — dyskretnie, efekt podbija ruch, nie zagłusza mowy.
SFX_FOR = {("beat", "burst"): ("uderzenie-4.mp3", -14), ("beat", "slam"): ("puenta-4.mp3", -15),
           ("beat", "strike"): ("glitch-4.mp3", -18), ("beat", "count"): ("licznik-3.mp3", -18), ("stat", ""): ("licznik-3.mp3", -18),
           ("beat", "reveal"): ("whoosh-2.mp3", -22), ("beat", "highlight"): ("whoosh-2.mp3", -22),
           ("beat", "meter"): ("narastanie-1.mp3", -20), ("beat", "timeline"): ("pop-1.mp3", -20),
           ("chat", ""): ("powiadomienie-3.mp3", -16), ("list", ""): ("pop-1.mp3", -20),
           ("title", ""): ("pop-1.mp3", -20), ("quote", ""): ("pop-1.mp3", -20), ("logos", ""): ("pop-1.mp3", -20),
           ("mockup", "kinetic"): ("whoosh-2.mp3", -22), ("mockup", ""): ("przycisk-2.mp3", -20),
           ("broll", ""): ("whoosh-2.mp3", -20), ("slate", ""): ("whoosh-2.mp3", -20), ("compare", ""): ("whoosh-2.mp3", -20),
           ("mockup", "subscribe"): ("pop-1.mp3", -20), ("click", ""): ("klik-2.mp3", -12)}
SFX_GAP = 0.8   # maks. jeden efekt na 0,8 s — inaczej „karabin”


def sfx_plan(cues):
    """Momenty plansz → [(s, plik, szczyt dBFS)], najwyżej jeden efekt na SFX_GAP."""
    plan, last = [], -9.0
    for t, kind, style in sorted(cues):
        hit = SFX_FOR.get((kind, style)) or SFX_FOR.get((kind, ""))
        if not hit or t - last < SFX_GAP:
            continue
        plan.append((t, str(SFX_DIR / hit[0]), hit[1]))
        last = t
    return plan


def add_sfx(audio, plan, out_wav):
    """Dokłada efekty do gotowej ścieżki (głos + muzyka): każdy przesunięty na swój moment, szczyt do zadanego dBFS."""
    if not plan:
        return audio
    inputs, graph, labels = ["-i", str(audio)], "", []
    for i, (t, path, peak) in enumerate(plan, start=1):
        m = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "astats=measure_perchannel=none:measure_overall=Peak_level",
                            "-f", "null", "-"], capture_output=True, text=True).stderr
        cur = float([l for l in m.splitlines() if "Peak level" in l][-1].split()[-1])
        ms = int(round(max(0.0, t) * 1000))
        inputs += ["-i", path]
        graph += (f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={peak - cur:.2f}dB,"
                  f"adelay={ms}|{ms}[s{i}];")
        labels.append(f"[s{i}]")
    graph += f"[0:a]aresample=48000,aformat=channel_layouts=stereo[base];[base]{''.join(labels)}amix=inputs={len(plan) + 1}:normalize=0:duration=first[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[a]", "-c:a", "pcm_s16le",
                    str(out_wav)], check=True)
    return out_wav


def save_sfx(folder, comp):
    """Momenty plansz obok render.mp4 — assemble_short przesuwa je o swoje sklejki."""
    (folder / "sfx.json").write_text(json.dumps(comp.sfx_cues))
    return sfx_plan(comp.sfx_cues)


def finalize(raw, out, target=-14.0, music=None, sfx=None):
    """Render → plik do publikacji: (muzyka) + −14 LUFS (cel IG/TikTok), x264 CRF 20, a/v równe.

    Dwa przebiegi loudnorm (pomiar, potem liniowa korekta) — jednoprzebiegowy pompuje.
    loudnorm potrafi wydłużyć ścieżkę (.ai/memory/montaz-pulapki-synchronizacji),
    dlatego atrim do długości obrazu i kontrola na końcu.
    """
    video_len = probe_duration(raw, "v:0")
    audio = mix_music(raw, music, raw.with_name("mix.wav")) if music else raw
    audio = add_sfx(audio, sfx, raw.with_name("mix-sfx.wav")) if sfx else audio
    measure = subprocess.run(["ffmpeg", "-v", "info", "-i", str(audio), "-vn", "-af",
                              f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
    m = json.loads(measure[measure.rindex("{"):measure.rindex("}") + 1])
    chain = (f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
             f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
             f"linear=true,aresample=48000,atrim=0:{video_len:.3f}")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                    "-af", chain, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    drift = abs(probe_duration(out, "a:0") - probe_duration(out, "v:0"))
    if drift > 0.1:
        raise SystemExit(f"{out.name}: dźwięk i obraz różnią się o {drift:.2f} s")
    note = f", muzyka {music['file'].stem}" if music else ""
    return f"{out.name} ({out.stat().st_size / 1e6:.1f} MB, {m['input_i']} → {target} LUFS{note}, a/v {drift:.3f} s)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--format", action="append")
    ap.add_argument("--palette", action="append")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--snapshot", nargs="*", type=float)
    ap.add_argument("--finalize-only", action="store_true", help="tylko wykończ istniejące render.mp4")
    ap.add_argument("--export-studio", action="store_true", help="po renderze scal filmy tego worktree ze spisem Studia")
    a = ap.parse_args()
    clips = load_clips()
    variant_file = PACK / "storyboards" / f"{a.clip}.json"
    if "--" in a.clip and variant_file.exists():
        # wariant do testu A/B (np. ad-11-r1--ai-w-produkcji): osobny storyboard, ten sam klip
        board = json.load(open(variant_file))
        clip = next(c for c in clips if c["id"] == board["clip"])
    else:
        # dokładne id ma pierwszeństwo przed prefiksem (ep-module ≠ ep-module-1)
        clip = next((c for c in clips if c["id"] == a.clip), None) or next(c for c in clips if c["id"].startswith(a.clip))
        board = json.load(open(PACK / "storyboards" / f"{clip['id']}.json"))
    name = output_name(clip, board)
    if (a.render or a.finalize_only) and (LIBRARY / clip["id"] / "master.mp4").exists():
        # 08.12 (MK: „nie możemy tak urywać słów”): początek, koniec i sklejki na granicy słowa — kontrola po DŹWIĘKU
        # (obwiednia RMS + transkrypcja pierwszych/ostatnich 2 s). FAIL = render nie powstaje i nie idzie do Studia.
        import edge_check
        result = edge_check.check_clip(clip["id"])
        edge_check.save(result)
        edge_check.show(result)
        if not result["ok"]:
            raise SystemExit(f"✗ {clip['id']}: kontrola krawędzi nie przeszła — popraw zakres (WYTYCZNE-MONTAZU §2), render wstrzymany")
    if board.get("motion"):
        # 13.12 (MK o próbkach: „animacje + dźwięki — rewelacyjnie”): wariant <klip>--anim = gotowa rolka ze Studia
        # + warstwa ruchu i efektów (motion_samples.render_full). Głos i cięcia 1:1 z oryginału.
        import motion_samples
        spec = dict(board["motion"], clip=clip["id"], variant=a.clip, flash=board.get("flash"))
        if a.render or a.snapshot is not None or a.finalize_only:
            motion_samples.render_full(spec, snapshot=a.snapshot if a.snapshot is not None else None,
                                       reuse=a.finalize_only)
        return
    for fmt in a.format or board.get("formats", ["reels", "ad", "youtube"]):
        for pal in a.palette or palettes_for(board, clip, fmt):
            folder = OUT / name / f"{fmt}-{pal}"
            if a.finalize_only:
                if (folder / "render.mp4").exists():
                    FINAL.mkdir(parents=True, exist_ok=True)
                    comp = Composition(clip, board, fmt, pal)
                    comp.build()   # tylko momenty plansz pod efekty — bez ponownego renderu obrazu
                    print("  →", finalize(folder / "render.mp4", FINAL / f"{name}__{fmt}-{pal}.mp4", music=music_plan(board, clip["duration"] / tempo_for(board, fmt)), sfx=save_sfx(folder, comp)), flush=True)
                continue
            comp = Composition(clip, board, fmt, pal)
            stage(comp, folder)
            print(f"▣ {clip['id']} {fmt}-{pal}: {comp.total:.1f} s → {folder.relative_to(PROJECT)}", flush=True)
            if a.check:
                r = hf(["check", "."], folder)
                print((r.stdout + r.stderr)[-1500:])
            if a.snapshot:
                r = hf(["snapshot", ".", "--at", ",".join(str(t) for t in a.snapshot)], folder)
                print((r.stdout + r.stderr)[-600:])
            if a.render:
                raw = folder / "render.mp4"
                # 02.11: nieudany render zostawiał stary render.mp4, a finalize() kładł na nim nową muzykę —
                # w final/ lądował stary obraz z nowym czasem. Stary plik nie może udawać nowego.
                raw.unlink(missing_ok=True)
                r = hf(["render", ".", "-o", str(raw), "--fps", str(FPS), "--quality", "high"], folder)
                if not raw.exists():
                    print((r.stdout + r.stderr)[-800:])
                    continue
                FINAL.mkdir(parents=True, exist_ok=True)
                out = FINAL / f"{name}__{fmt}-{pal}.mp4"
                print("  →", finalize(raw, out, music=music_plan(board, comp.clip_len), sfx=save_sfx(folder, comp)), flush=True)


def auto_export(requested=False):
    """Eksport do Studia po renderze — od 10.12 TYLKO na jawne życzenie (--export-studio albo STUDIO_AUTO_EXPORT=1).
    Wcześniej szedł sam i z worktree szkiców zbił spis z 81 kart do 36. Teraz eksport scala, ale render szkicu
    i tak nie powinien trafiać do Studia bez decyzji."""
    import os as _os
    if not (requested or _os.environ.get("STUDIO_AUTO_EXPORT", "0") == "1"):
        print("  Studio: bez eksportu (domyślnie). Do Studia: python3 tools/studio_publish.py final/samples/<plik>.mp4 "
              "(wskazane filmy, z bramkami) albo python3 tools/export_studio.py (scalenie renderów tego worktree); "
              "jednorazowo: package.py --export-studio, a w każdym narzędziu (też assemble_*) STUDIO_AUTO_EXPORT=1.")
        return
    try:
        import export_studio
        code = export_studio.main([])
        if code:
            print(f"  ⚠ eksport do Studia odmówił zapisu (kod {code}) — spis bez zmian")
    except Exception as error:   # eksport nie może zatrzymać montażu
        print(f"  ⚠ eksport do Studia: {error}")


if __name__ == "__main__":
    main()
    if any(a in sys.argv for a in ("--render", "--finalize-only")):
        auto_export("--export-studio" in sys.argv)
