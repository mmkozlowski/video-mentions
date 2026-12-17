#!/usr/bin/env python3.13
"""Weryfikator okładek: automatyczna część checklisty cmo (vault: marketing/produkcja-wideo/okladki-checklista-weryfikatora.md).

Tylko raport. Niczego nie publikuje, nie zmienia statusu ani publishAt, nie poprawia okładek. Decyzję (Studio / zwrot do
produkcji / karta do MK) podejmuje agent cover-verifier po ocenie wizualnej — prompt: cover_verifier_prompt.md.

  python3.13 tools/cover_verify.py card <id karty|klucz Studia> [--variant V] [--format F] [--thumb N]
  python3.13 tools/cover_verify.py file <okładka.jpg> --kind rolka|odcinek [--video plik.mp4] [--title "tytuł"]
      wspólne: [--cover-text "tekst z okładki"] [--cover-spec spec.json] [--transcript plik.txt|.json] [--cut wycinek.png]
               [--cards-json odpowiedź-/api/videos.json] [--save]
  python3.13 tools/cover_verify.py record <slot> --sha <sha256> --result pass|fail [--failed "A1: …"]… [--report raport.json]
  python3.13 tools/cover_verify.py tab        # handle zakładki Orki cmo-produkcja-wideo (do zwrotu ✗)

Wynik `card`/`file` (stdout, JSON): {slot, kind, cover, sha256, cover_text, checks:[{id, ok, detail}], auto_ok,
needs_visual:[…], hints:[…]}. ok = true / false / null (nie dało się sprawdzić automatem — ocenia agent).
Kody wyjścia: 0 automat ✓, 1 jakiś ✗, 2 złe wejście, 3 karta bez zaprojektowanej okładki, 4 bez ✗, ale coś nierozstrzygnięte.

Co sprawdza automat:
  M1/M2/M5  raport thumb_check (`<okładka>.check.json`) dla TEGO obrazu (sha256); M2 dodatkowo: wycinek z
            ~/Youtube Projects/Mój ryj/wyciete-*/*-cut.png. Bez raportu: --cut uruchamia thumb_check (pisze raport obok
            okładki — tylko w worktree produkcji, nigdy w folderze Studia ani w głównym vaulcie).
  M8        1280×720, < 2 MB; prawy dolny róg (pasek czasu YT) mierzony gęstością krawędzi — zajęty = do oka, nie ✗.
  A6        hasło okładki rolki pada (jako fraza) w transkrypcie bieżącego pliku; data okładki vs plik/ostatnia wersja
            to tylko ostrzeżenie. Bez transkryptu albo hasła — dawne porównanie dat z notką.
  A3 / M9   każde słowo i liczba z okładki pada w transkrypcie (A3: całe nagranie po cięciu; M9: pierwsza minuta).
Stan prób (licznik ✗ na okładkę): $STUDIO_SHARED/cover-verify/state.json, poza gitem i poza worktree.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
DATA = PROJECT / "data"
SHARED = Path(os.path.expanduser(os.environ.get("STUDIO_SHARED", "~/Media/flowbiz-wideo")))
VAULT = Path(os.path.expanduser(os.environ.get("STUDIO_VAULT", "~/Documents/Obsidian Vault")))
STUDIO_URL = os.environ.get("STUDIO_URL", "http://127.0.0.1:4318")
STATE_DIR = SHARED / "cover-verify"
STATE_FILE = STATE_DIR / "state.json"

COVER_SUFFIX = "__cover.jpg"
CUT_PATTERN = re.compile(r"/Youtube Projects/Mój ryj/wyciete-[^/]+/[^/]+-cut\.png$")
THUMB_SIZE = (1280, 720)
THUMB_MAX_BYTES = 2 * 1024 * 1024
# Pasek czasu trwania YouTube: ok. 120×50 px przy 1280×720 + margines — liczymy na pudełku 200×80 z prawego dołu.
CORNER_BOX = (200, 80)
CORNER_EDGE_MAX = 0.03     # udział pikseli z krawędzią; powyżej = coś tam jest → ocena okiem
EDGE_GRADIENT = 40
A6_TOLERANCE_S = 60
A6_GAP_WORDS = 3          # wtrącone słowa między słowami hasła
A6_MIN_WORDS_FOR_SLACK = 4  # od tylu słów treści jedno może się nie znaleźć (zapis Whispera)
M9_SECONDS = 60
WORDS_PER_SECOND = 2.5     # gdy transkrypt nie ma czasów: pierwsza minuta ≈ 150 słów
FORBIDDEN = {r"\bautonomiczn": "C2: słowo „autonomiczny”", r"\bmake\b": "C2: promowanie Make"}

VISUAL = {
    "rolka": ["A1", "A2", "A4", "A5", "A7", "C1", "C2", "C3", "C4"],
    "odcinek": ["M3", "M4", "M6", "M7", "M10", "C1", "C2", "C3", "C4"],
}
AUTO = {"rolka": ["A6", "A3"], "odcinek": ["M1", "M2", "M5", "M8", "M9"]}

PL_NUMBERS = {
    "0": ["zero"], "1": ["jeden", "jedna", "jedno"], "2": ["dwa", "dwie", "dwóch"], "3": ["trzy", "trzech"],
    "4": ["cztery", "czterech"], "5": ["pięć", "pięciu"], "6": ["sześć"], "7": ["siedem"], "8": ["osiem"],
    "9": ["dziewięć"], "10": ["dziesięć"], "11": ["jedenaście"], "12": ["dwanaście"], "13": ["trzynaście"],
    "14": ["czternaście"], "15": ["piętnaście"], "16": ["szesnaście"], "17": ["siedemnaście"], "18": ["osiemnaście"],
    "19": ["dziewiętnaście"], "20": ["dwadzieścia"], "30": ["trzydzieści"], "40": ["czterdzieści"],
    "50": ["pięćdziesiąt"], "60": ["sześćdziesiąt"], "70": ["siedemdziesiąt"], "80": ["osiemdziesiąt"],
    "90": ["dziewięćdziesiąt"], "100": ["sto"], "1000": ["tysiąc"],
}


class InputError(Exception):
    """Złe wejście (brak pliku, brak karty) — kod 2."""


def check(check_id, ok, detail, **evidence):
    return {"id": check_id, "ok": ok, "detail": detail, **({"evidence": evidence} if evidence else {})}


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------- słowa okładki vs transkrypt (A3, M9) ----------

def fold(text):
    """Małe litery bez polskich znaków: „Pól” i „pola” porównujemy po rdzeniu, nie po ogonku."""
    text = text.lower().replace("ł", "l")
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")


def tokens(text):
    return re.findall(r"\d+(?:[.,]\d+)?|[^\W\d_]+", text.lower())


def cover_words(text):
    """Słowa do sprawdzenia: liczby zawsze, słowa od 3 liter (spójniki i przyimki nie niosą treści)."""
    seen, words = set(), []
    for token in tokens(text):
        if (token[0].isdigit() or len(token) >= 3) and token not in seen:
            seen.add(token)
            words.append(token)
    return words


def common_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def same_word(cover_word, spoken):
    """Odmiana po polsku: wspólny rdzeń. Krótkie słowa prawie dosłownie, dłuższe — rdzeń ≥ długość − 3."""
    a, b = fold(cover_word), fold(spoken)
    if a == b:
        return True
    prefix = common_prefix(a, b)
    if len(a) <= 4:
        return prefix >= 3 and prefix >= min(len(a), len(b)) - 1 and abs(len(a) - len(b)) <= 2   # kody/kodów, pól/pola
    return prefix >= max(4, len(a) - 3) and prefix >= len(b) - 4


def number_forms(token):
    digits = token.replace(",", ".")
    return [digits, token] + PL_NUMBERS.get(digits, [])


def find_word(word, spoken):
    """Pierwsze wystąpienie słowa okładki w transkrypcie: indeks w `spoken` [(słowo, czas|None)] albo None."""
    forms = number_forms(word) if word[0].isdigit() else [word]
    for index, (token, _) in enumerate(spoken):
        if any(token == form or (not form[0].isdigit() and same_word(form, token)) for form in forms):
            return index
    return None


def quote(spoken, index, around=4):
    return " ".join(token for token, _ in spoken[max(0, index - around):index + around + 1])


def words_check(check_id, text, spoken, limit_s=None):
    """A3 (całe nagranie) albo M9 (do `limit_s`). spoken = [(token, czas w s albo None)]."""
    if not text.strip():
        return check(check_id, None, "brak tekstu okładki — podaj --cover-text (przepisany z obrazu) albo --cover-spec")
    if not spoken:
        return check(check_id, None, "brak transkryptu — podaj --transcript (po cięciu, z czasami gdy się da)")
    timed = all(at is not None for _, at in spoken)
    window = spoken
    approx = False
    if limit_s is not None:
        if timed:
            window = [(token, at) for token, at in spoken if at <= limit_s]
        else:
            window, approx = spoken[:int(limit_s * WORDS_PER_SECOND)], True
    found, missing = [], []
    for word in cover_words(text):
        index = find_word(word, window)
        if index is None:
            missing.append(word)
        else:
            found.append({"word": word, "heard": window[index][0], "at": window[index][1], "quote": quote(window, index)})
    scope = "" if limit_s is None else f" w pierwszych {limit_s} s" + (" (przybliżenie: transkrypt bez czasów)" if approx else "")
    if missing:
        return check(check_id, False, f"nie pada w nagraniu{scope}: " + ", ".join(missing), found=found, missing=missing)
    return check(check_id, True, f"wszystkie słowa i liczby okładki padają w nagraniu{scope}", found=found)


def load_transcript(path):
    """Plik .txt (bez czasów) albo .json: Whisper ({segments:[{words:[{word,start}]}]}), lista słów albo {heard}."""
    path = Path(path)
    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "segments" in data:
            words = [w for seg in data["segments"] for w in seg.get("words", [])]
            if words:
                return [(token, float(w["start"])) for w in words for token in tokens(w["word"])]
            return [(token, None) for seg in data["segments"] for token in tokens(seg.get("text", ""))]
        if isinstance(data, list):
            return [(token, float(w["start"])) for w in data for token in tokens(w["word"])]
        if isinstance(data, dict) and "heard" in data:
            return [(token, None) for token in tokens(data["heard"])]
        raise InputError(f"{path.name}: nieznany format transkryptu")
    return [(token, None) for token in tokens(path.read_text(encoding="utf-8"))]


def clip_transcript(clip, data_dir=DATA):
    """Transkrypt rolki z repo: słowa z czasami po cięciu (zakresy klipu na transkrypcie źródła), potem tekst
    po cięciu (verify.json `heard`), potem tekst klipu (clips.json). Zwraca (spoken, źródło) albo ([], None)."""
    def read(name, default):
        file = data_dir / name
        return json.loads(file.read_text(encoding="utf-8")) if file.exists() else default
    clips = {c["id"]: c for c in read("clips.json", []) + read("external-clips.json", [])}
    entry = clips.get(clip)
    if entry and entry.get("ranges"):
        source = data_dir / "transcripts" / f"{entry['source']}.json"
        if source.exists():
            words = [w for seg in json.loads(source.read_text(encoding="utf-8"))["segments"] for w in seg.get("words", [])]
            spoken, offset = [], 0.0
            for start, end in entry["ranges"]:
                for w in words:
                    if start <= w["start"] < end:
                        spoken += [(token, round(offset + w["start"] - start, 2)) for token in tokens(w["word"])]
                offset += end - start
            if spoken:
                return spoken, f"data/transcripts/{entry['source']}.json w zakresach klipu {clip}"
    heard = (read("verify.json", {}).get(clip) or {}).get("heard")
    if heard:
        return [(token, None) for token in tokens(heard)], f"data/verify.json[{clip}].heard (po cięciu)"
    if entry and entry.get("transcript"):
        return [(token, None) for token in tokens(entry["transcript"])], f"data/clips.json[{clip}].transcript"
    return [], None


# ---------- obraz (M1/M2/M5 z thumb_check, M8) ----------

def gate_checks(cover, cut=None, run_thumb_check=None):
    """M1, M2, M5 z raportu thumb_check dla tego obrazu (sha256). Brak/nieaktualny raport + --cut → nowy pomiar."""
    report_file = Path(cover).with_suffix(".check.json")
    report = json.loads(report_file.read_text(encoding="utf-8")) if report_file.exists() else None
    sha = file_sha256(cover)
    fresh = report is not None and report.get("image_sha256") == sha
    if not fresh and cut:
        report = (run_thumb_check or thumb_check_subprocess)(cover, cut)
        fresh = report is not None and report.get("image_sha256") == sha
    if not fresh:
        why = "brak raportu thumb_check" if report is None else "raport thumb_check dotyczy innej wersji obrazu"
        detail = f"{why} — produkcja: python3.13 tools/thumb_check.py <okładka> <wycinek.png>"
        return [check(cid, False, detail) for cid in ("M1", "M2", "M5")], None
    failed = report.get("failed") or []
    metrics = report.get("metrics") or {}

    def reasons(prefixes):
        return [reason for reason in failed if reason.split(":")[0] in prefixes]

    m1 = reasons(("M1",))
    m2 = reasons(("M2",))
    cut_path = report.get("cut") or ""
    if not CUT_PATTERN.search(cut_path):
        m2.append(f"M2: wycinek spoza ~/Youtube Projects/Mój ryj/wyciete-*/*-cut.png ({cut_path or 'brak ścieżki'})")
    m5 = reasons(("M5", "M3/M5"))
    measured = f"oczy {metrics.get('eyes_pct', '–')}%, twarz {metrics.get('face_width_pct', '–')}%"
    return [
        check("M1", not m1, "; ".join(m1) or f"PASS thumb_check: {measured}"),
        check("M2", not m2, "; ".join(m2) or f"wycinek MK {Path(cut_path).name}, alfa {metrics.get('cut_transparent_pct', '–')}%"),
        check("M5", not m5, "; ".join(m5) or f"bez powiększenia wycinka (skala ×{metrics.get('cut_scale', '–')})"),
    ], report


def thumb_check_subprocess(cover, cut):
    """thumb_check potrzebuje cv2 — tylko python3.13 go ma (pamięć bramka-miniatur-thumb-check)."""
    subprocess.run(["python3.13", str(TOOLS / "thumb_check.py"), str(cover), str(cut)], capture_output=True)
    report_file = Path(cover).with_suffix(".check.json")
    return json.loads(report_file.read_text(encoding="utf-8")) if report_file.exists() else None


def corner_edge_share(img):
    """Udział pikseli z wyraźną krawędzią w prawym dolnym rogu (pasek czasu trwania YouTube)."""
    gray = np.asarray(img.convert("L"), dtype=np.int16)
    w, h = CORNER_BOX
    box = gray[-h:, -w:]
    gx = np.abs(np.diff(box, axis=1))[:-1, :]
    gy = np.abs(np.diff(box, axis=0))[:, :-1]
    return float(((gx > EDGE_GRADIENT) | (gy > EDGE_GRADIENT)).mean())


def m8_check(cover):
    size = Path(cover).stat().st_size
    with Image.open(cover) as img:
        dims = img.size
        share = corner_edge_share(img) if dims == THUMB_SIZE else None
    problems = []
    if dims != THUMB_SIZE:
        problems.append(f"{dims[0]}×{dims[1]} zamiast 1280×720")
    if size >= THUMB_MAX_BYTES:
        problems.append(f"{size / 1024 / 1024:.2f} MB (limit < 2 MB)")
    if problems:
        return check("M8", False, "; ".join(problems))
    basics = f"1280×720, {size / 1024:.0f} KB"
    if share > CORNER_EDGE_MAX:
        return check("M8", None, f"{basics}; prawy dolny róg zajęty ({share:.1%} krawędzi) — ocenić okiem, czy pasek czasu coś zasłoni",
                     corner_edges=round(share, 4))
    return check("M8", True, f"{basics}; prawy dolny róg pusty ({share:.1%} krawędzi)", corner_edges=round(share, 4))


# ---------- aktualność okładki rolki (A6) ----------

def phrase_match(text, spoken):
    """Czy hasło okładki pada w transkrypcie jako fraza: słowa po kolei, bez względu na wielkość liter, interpunkcję
    i polskie znaki (fold), z odmianą (same_word) i liczbami słownie. Między kolejnymi słowami hasła wolno wtrącić
    do A6_GAP_WORDS słów („przestaje pamiętać *moje* wytyczne”); przy ≥ 4 słowach treści jedno może się nie znaleźć
    (Whisper pisze „chat” za „czat”). Zwraca (ok, found:[…], missing:[…], quote) — quote to fragment z najlepszym trafieniem."""
    words = cover_words(text)
    if not words:
        return False, [], [], ""
    allowed_missing = 1 if len(words) >= A6_MIN_WORDS_FOR_SLACK else 0

    def matches(word, token):
        if word[0].isdigit():
            return token in number_forms(word)
        return fold(word) == fold(token) or same_word(word, token)

    best = None
    for start, (token, _) in enumerate(spoken):
        # okno zaczyna się na pierwszym albo (gdy wolno jednego pominąć) drugim słowie hasła
        for first in range(min(allowed_missing + 1, len(words))):
            if not matches(words[first], token):
                continue
            found, missing, position = [words[first]], words[:first], start
            for word in words[first + 1:]:
                hit = next((i for i in range(position + 1, min(len(spoken), position + 2 + A6_GAP_WORDS))
                            if matches(word, spoken[i][0])), None)
                if hit is None:
                    missing.append(word)
                else:
                    found.append(word)
                    position = hit
            if best is None or len(missing) < len(best[1]):
                best = (found, missing, " ".join(t for t, _ in spoken[start:position + 1]))
            if not best[1]:
                return True, best[0], [], best[2]
    if best is None:
        return False, [], words, ""
    return len(best[1]) <= allowed_missing, best[0], best[1], best[2]


def a6_dates(cover, video=None, versions=()):
    """Porównanie dat: (okładka starsza?, opis) albo (None, powód), gdy nie ma z czym porównać."""
    cover_time = Path(cover).stat().st_mtime
    marks = []
    if video and Path(video).exists():
        marks.append(("plik rolki", Path(video).stat().st_mtime))
    for version in versions or []:
        if version.get("at"):
            marks.append((f"wersja z {version['at']}", datetime.datetime.fromisoformat(version["at"]).timestamp()))
            break     # versions[0] = bieżąca (najnowsza) — export_studio wstawia na początek
    if not marks:
        return None, "brak pliku rolki i historii wersji — nie da się porównać"
    label, newest = max(marks, key=lambda mark: mark[1])
    stamp = lambda t: datetime.datetime.fromtimestamp(t).isoformat(timespec="minutes")
    if cover_time + A6_TOLERANCE_S < newest:
        return True, f"okładka z {stamp(cover_time)} starsza niż {label} ({stamp(newest)})"
    return False, f"okładka z {stamp(cover_time)} ≥ {label} ({stamp(newest)})"


def a6_check(cover, video=None, versions=(), text="", spoken=()):
    """A6: okładka pasuje do bieżącego pliku rolki. Rozstrzyga hasło w transkrypcie nowego pliku; data to tylko
    ostrzeżenie (17.12: ch-vacu-1/2 dostały ✗ za starszą okładkę, choć hasło padało w nowym cięciu).
    Bez hasła albo bez transkryptu — dawne porównanie dat z notką."""
    older, dates = a6_dates(cover, video, versions)
    if text.strip() and spoken:
        ok, found, missing, fragment = phrase_match(text, spoken)
        warning = f"; uwaga: {dates} — nie przesądza" if older else f"; {dates}"
        if ok:
            note = f" (bez: {', '.join(missing)})" if missing else ""
            return check("A6", True, f"hasło pada w transkrypcie bieżącego pliku{note}: „{fragment}”{warning}",
                         found=found, missing=missing, date_warning=bool(older))
        return check("A6", False, f"hasła okładki nie ma w transkrypcie bieżącego pliku (brak: {', '.join(missing)}) — "
                     f"okładka od innego cięcia{warning}", found=found, missing=missing, date_warning=bool(older))
    note = "brak transkryptu" if text.strip() else "brak hasła okładki"
    if older is None:
        return check("A6", None, f"{dates}; {note}")
    if older:
        return check("A6", False, f"{dates} — hak/liczby mogły się zmienić po cięciu ({note}: tylko porównanie dat)")
    return check("A6", True, f"{dates} ({note}: tylko porównanie dat)")


# ---------- wejście: karta Studia albo plik ----------

def studio_cards(cards_json=None):
    if cards_json:
        return json.loads(Path(cards_json).read_text(encoding="utf-8"))["cards"]
    with urllib.request.urlopen(f"{STUDIO_URL}/api/videos", timeout=30) as response:
        return json.load(response)["cards"]


def find_card(cards, ident):
    for card in cards:
        if ident in (card.get("key"), card.get("id")):
            return card
    raise InputError(f"brak karty {ident} w Studiu")


def manifest_card(project_root, card_id):
    """Karta ze spisu v2 we wspólnym folderze (to samo, co czyta Studio), z pełnymi ścieżkami thumb/file/versions."""
    manifest = Path(project_root) / "exports" / "studio-manifest-v2.json"
    if not manifest.exists():
        return None
    return next((c for c in json.loads(manifest.read_text(encoding="utf-8")).get("cards", []) if c.get("id") == card_id), None)


def spec_text(spec_file):
    """Tekst z okładki rolki ze specyfikacji reel_cover.py: pola hasła + dopowiedzenie (pigułka branży to etykieta)."""
    spec = json.loads(Path(spec_file).read_text(encoding="utf-8"))
    return " ".join(list(spec.get("lines") or []) + ([spec["sub"]] if spec.get("sub") else []))


def resolve_card(card, variant_id=None, format_id=None, thumb_index=None, shared=SHARED, vault=VAULT):
    """Okładka karty tak, jak ją widzi Studio. Rolka: format.thumb (`*__cover.jpg`), odcinek: episode.thumbs[i].image."""
    kind = card.get("kind")
    if kind == "odcinek":
        thumbs = [(i, t) for i, t in enumerate((card.get("episode") or {}).get("thumbs") or []) if t.get("image")]
        if not thumbs:
            return None
        if thumb_index is None:
            # domyślnie najnowszy obraz — wyzwalacz to „nowa albo zmieniona okładka”
            thumb_index, thumb = max(thumbs, key=lambda it: (vault / it[1]["image"]).stat().st_mtime if (vault / it[1]["image"]).exists() else 0)
        else:
            thumb = dict(thumbs).get(thumb_index)
            if thumb is None:
                raise InputError(f"{card['id']}: brak miniatury nr {thumb_index} z obrazem")
        episode = card.get("episode") or {}
        titles = episode.get("titles") or []
        chosen = episode.get("chosenTitle")
        title = (titles[chosen] if chosen is not None and chosen < len(titles) else (titles[0] if titles else {})).get("text", card.get("title", ""))
        return {"kind": "odcinek", "slot": f"{card['id']}/thumb:{thumb['image']}", "cover": vault / thumb["image"],
                "cover_text": thumb.get("text", ""), "cover_text_source": f"episode.thumbs[{thumb_index}].text (Studio)",
                "title": title, "clip": card["id"], "video": None, "versions": [], "card": card}
    # /api/videos nie podaje ścieżek plików (tylko thumbUrl) — wariant i format bierzemy ze spisu v2 projektu
    root = shared / "projects" / card.get("project", "recording-library")
    listed = manifest_card(root, card["id"]) or card
    primary = card.get("primary") or listed.get("primary") or {}
    variant_id = variant_id or primary.get("variant")
    variant = next((v for v in listed.get("variants", []) if v["id"] == variant_id), None)
    if variant is None:
        raise InputError(f"{card['id']}: brak wariantu {variant_id}")
    format_id = format_id or (primary.get("format") if variant_id == primary.get("variant") else variant["formats"][0]["format"])
    fmt = next((f for f in variant["formats"] if f["format"] == format_id), None)
    if fmt is None:
        raise InputError(f"{card['id']}: brak formatu {format_id} w wariancie {variant_id}")
    if not (fmt.get("thumb") or "").endswith(COVER_SUFFIX):
        return None   # klatka z filmu, nie zaprojektowana okładka — nie ma czego weryfikować
    return {"kind": "rolka", "slot": f"{card['id']}/{variant_id}/{format_id}", "cover": root / fmt["thumb"],
            "cover_text": variant.get("hook") or "", "cover_text_source": f"hook wariantu {variant_id} (karta, nie obraz)",
            "title": card.get("title", ""), "clip": variant_id.split("--")[0], "video": root / fmt["file"] if fmt.get("file") else None,
            "versions": fmt.get("versions") or [], "card": card}


def hints_for(target, text):
    hints = []
    card = target.get("card") or {}
    if "vacu" in (card.get("id", "") + card.get("group", "")).lower():
        hints.append("C1: VacuActiv — bez zgody klienta okładka nie idzie nigdzie poza Studio (szkic)")
    words = tokens(text)
    if target["kind"] == "odcinek":
        hints.append(f"M4: hasło ma {len(words)} słów (wymóg 3–8)")
        title_words = {fold(w) for w in tokens(target.get("title", "")) if len(w) >= 3}
        shared_words = sorted({w for w in words if len(w) >= 3 and fold(w) in title_words})
        if shared_words:
            hints.append("M4: wspólne z tytułem (ma dopowiadać, nie powtarzać): " + ", ".join(shared_words))
    if text.strip() and not text.strip().endswith("?"):
        hints.append("C4/A1: tekst okładki nie kończy się pytajnikiem — sprawdź, czy to pytanie, nie teza")
    return hints


def verify(target, cover_text=None, cover_spec=None, transcript=None, cut=None, run_thumb_check=None, data_dir=DATA):
    cover = Path(target["cover"])
    if not cover.is_file():
        raise InputError(f"brak pliku okładki {cover}")
    text, text_source = target.get("cover_text", ""), target.get("cover_text_source", "")
    if cover_spec:
        text, text_source = spec_text(cover_spec), f"spec {Path(cover_spec).name}"
    if cover_text is not None:
        text, text_source = cover_text, "--cover-text"
    if transcript:
        spoken, transcript_source = load_transcript(transcript), str(transcript)
    else:
        spoken, transcript_source = clip_transcript(target.get("clip") or "", data_dir)
    checks = []
    if target["kind"] == "odcinek":
        gate, _ = gate_checks(cover, cut, run_thumb_check)
        checks += gate + [m8_check(cover), words_check("M9", text, spoken, M9_SECONDS)]
    else:
        checks += [a6_check(cover, target.get("video"), target.get("versions"), text, spoken), words_check("A3", text, spoken)]
    lowered = fold(text)
    for pattern, reason in FORBIDDEN.items():
        if re.search(pattern, lowered):
            checks.append(check("C2", False, f"{reason} na okładce"))
    needs_visual = [cid for cid in VISUAL[target["kind"]] if not any(c["id"] == cid and c["ok"] is False for c in checks)]
    needs_visual += [c["id"] for c in checks if c["ok"] is None]
    return {
        "slot": target["slot"], "kind": target["kind"], "cover": str(cover), "sha256": file_sha256(cover),
        "cover_text": text, "cover_text_source": text_source, "transcript_source": transcript_source,
        "checks": checks, "auto_ok": all(c["ok"] is True for c in checks),
        "needs_visual": needs_visual, "hints": hints_for(target, text),
        "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }


def exit_code(report):
    if any(c["ok"] is False for c in report["checks"]):
        return 1
    return 0 if report["auto_ok"] else 4


# ---------- licznik prób: ✗ → zwrot do produkcji, drugie ✗ tej samej okładki → karta do MK ----------

def record(slot, sha, result, failed=(), report=None, state_file=STATE_FILE, now=None):
    """Zapisuje werdykt (automat + oko) i mówi, co dalej: publish / return_to_production / escalate_to_mk.
    Ta sama wersja obrazu z tym samym wynikiem drugi raz nie liczy się jako nowa próba (`repeat`: nic nie wysyłaj)."""
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    attempts = state.setdefault(slot, {"attempts": []})["attempts"]
    repeat = bool(attempts) and attempts[-1]["sha256"] == sha and attempts[-1]["result"] == result
    if not repeat:
        attempts.append({"at": (now or datetime.datetime.now()).isoformat(timespec="seconds"), "sha256": sha,
                         "result": result, "failed": list(failed), "report": report})
    fails = 0
    for attempt in reversed(attempts):
        if attempt["result"] != "fail":
            break
        fails += 1
    action = "publish" if result == "pass" else ("escalate_to_mk" if fails >= 2 else "return_to_production")
    state_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_file.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(state_file)
    previous = [a for a in attempts if a["result"] == "fail" and a["sha256"] != sha]
    return {"slot": slot, "action": action, "consecutive_fails": fails, "repeat": repeat,
            "previous_failed_version": previous[-1] if previous and action == "escalate_to_mk" else None}


# ---------- zakładka produkcji (zwrot ✗) ----------

PRODUCTION_WORKTREE = "/video-mentions/cmo-produkcja-wideo"


def production_tab(terminals_json):
    """Handle zakładki w worktree cmo-produkcja-wideo z `orca terminal list --json` (widoczna przed osieroconą).
    orca-dzial.sh zna tylko zakładki działów w worktree team — tej nie znajdzie."""
    data = json.loads(terminals_json)["result"]
    terminals = data["terminals"] if isinstance(data, dict) else data
    rows = [t for t in terminals if (t.get("worktreePath") or "").rstrip("/").endswith(PRODUCTION_WORKTREE)]
    rows.sort(key=lambda t: bool(t.get("orphaned")))
    return rows[0]["handle"] if rows else None


def orca_terminals():
    env = {k: v for k, v in os.environ.items() if not k.startswith("ORCA_RUNTIME_SOURCE_") and k != "ORCA_TERMINAL_HANDLE"}
    env["PATH"] = "/Applications/Orca.app/Contents/Resources/bin:" + env.get("PATH", "/usr/bin:/bin")
    return subprocess.run(["orca", "terminal", "list", "--json"], capture_output=True, text=True, env=env, check=True).stdout


# ---------- CLI ----------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("card", "file"):
        p = sub.add_parser(name)
        p.add_argument("target")
        p.add_argument("--cover-text")
        p.add_argument("--cover-spec")
        p.add_argument("--transcript")
        p.add_argument("--cut")
        p.add_argument("--save", action="store_true", help="raport do $STUDIO_SHARED/cover-verify/reports/")
        if name == "card":
            p.add_argument("--variant")
            p.add_argument("--format")
            p.add_argument("--thumb", type=int)
            p.add_argument("--cards-json")
        else:
            p.add_argument("--kind", choices=["rolka", "odcinek"], required=True)
            p.add_argument("--video")
            p.add_argument("--title", default="")
            p.add_argument("--clip", help="id klipu do transkryptu z repo (domyślnie z nazwy pliku)")
    r = sub.add_parser("record")
    r.add_argument("slot")
    r.add_argument("--sha", required=True)
    r.add_argument("--result", choices=["pass", "fail"], required=True)
    r.add_argument("--failed", action="append", default=[])
    r.add_argument("--report")
    sub.add_parser("tab")
    args = parser.parse_args(argv)

    try:
        if args.command == "tab":
            handle = production_tab(orca_terminals())
            if not handle:
                print("brak zakładki w worktree cmo-produkcja-wideo", file=sys.stderr)
                return 2
            print(handle)
            return 0
        if args.command == "record":
            print(json.dumps(record(args.slot, args.sha, args.result, args.failed, args.report), ensure_ascii=False, indent=1))
            return 0
        if args.command == "card":
            target = resolve_card(find_card(studio_cards(args.cards_json), args.target), args.variant, args.format, args.thumb)
            if target is None:
                print(json.dumps({"card": args.target, "status": "no_cover",
                                  "detail": "brak zaprojektowanej okładki (rolka: thumb to klatka z filmu; odcinek: brak miniatury z obrazem)"},
                                 ensure_ascii=False))
                return 3
        else:
            cover = Path(args.target).resolve()
            clip = args.clip or re.split(r"--|__", cover.stem)[0]
            target = {"kind": args.kind, "slot": f"file:{cover}", "cover": cover, "cover_text": "", "cover_text_source": "",
                      "title": args.title, "clip": clip, "video": args.video, "versions": []}
        report = verify(target, args.cover_text, args.cover_spec, args.transcript, args.cut)
    except InputError as error:
        print(f"✗ {error}", file=sys.stderr)
        return 2
    if args.save:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        out = STATE_DIR / "reports" / f"{re.sub(r'[^A-Za-z0-9_.-]+', '_', report['slot'])[:120]}-{stamp}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        report["report_file"] = str(out)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return exit_code(report)


if __name__ == "__main__":
    sys.exit(main())
