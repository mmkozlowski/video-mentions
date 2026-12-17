#!/usr/bin/env python3
"""Kontrola sensu GOTOWEJ rolki przed publikacją → qa/<id>.json (punkty A–H, każdy z oceną i cytatem miejsca).

MK 08.12: „rolki mają przestać do mnie trafiać z błędami”. Katalog błędów i przyczyny: qa/cut-errors.jsonl,
WYTYCZNE-MONTAZU §2 „Gdzie i dlaczego urywamy”.

  A urwane słowo na końcu / na cięciu       — edge_check (master + cięcia na nagraniu źródłowym), deterministycznie
  B urwane słowo na początku / start w słowie — edge_check, deterministycznie
  C zdanie wyrwane z kontekstu               — przegląd przez model
  D zająknięcie, wypełniacz, zbitka           — filler_scan (tropy + transkrypcja połówek) → przegląd przez model
  E fragment niezrozumiały                    — przegląd przez model (transkrypt gotowego pliku)
  F pojęcie bez wyjaśnienia dla widza        — przegląd przez model (mowa + teksty z ekranów storyboardu)
  G widoczne cięcie bez przykrycia           — skrypt: sklejka bez zmiany planu (zoom-cut) i bez planszy/przebitki
  H nieaktualny fakt na planszy              — skrypt: tekst planszy z ceną/licencją/płatną funkcją bez wpisu „facts”
                                                z datą weryfikacji ≤ 14 dni

Transkrypcja lokalna (mlx whisper turbo, gotowy plik z final/samples). Przegląd: `claude -p` — idzie sam TEKST
transkryptu i tekstów z ekranów, nigdy nagranie. Przykłady (few-shot) z qa/cut-errors.jsonl.

  python3 tools/qa_review.py r2711-z8 [--file final/samples/r2711-z8__reels-F.mp4]
  python3 tools/qa_review.py r2711-z8 --override "powód" --by Mateusz   # ręczny wyjątek, zapisany w qa/<id>.json
"""
import argparse
import datetime
import json
import re
import subprocess
import tempfile
from pathlib import Path

import edge_check
import filler_scan
from sources import LIBRARY, PROJECT

QA = PROJECT / "qa"
ERRORS = QA / "cut-errors.jsonl"
FINAL = PROJECT / "final" / "samples"
STORYBOARDS = PROJECT / "packaging" / "storyboards"
TEMPO = 1.05            # package.py: rolki przyspieszone 1,05×
ZOOM_GAP = 0.45         # package.zooms(): sklejka bliżej niż 0,45 s od poprzedniej nie dostaje zmiany planu (14.12: było 0,6)
CATEGORIES = {
    "A": "urwane słowo na końcu albo na cięciu",
    "B": "urwane słowo na początku albo start w środku słowa",
    "C": "zdanie wyrwane z kontekstu (fragment bez zdania, do którego należy; słowo-poprawka zostawione samo)",
    "D": "zająknięcie, wypełniacz (yyy, eee, y cy), powtórzona sylaba, zaczęte i porzucone słowo, zbitka liter",
    "E": "fragment niezrozumiały albo bez sensu (np. zbitka po sklejce dwóch ujęć)",
    "F": "pojęcie albo etap bez wyjaśnienia dla widza (ani w mowie, ani na ekranie w tej samej scenie)",
    "G": "widoczne cięcie bez przykrycia (brak zoom-cut i brak planszy/przebitki)",
    "H": "nieaktualny fakt na planszy (cena, licencja, płatna funkcja, liczba) bez weryfikacji z ostatnich 14 dni "
         "albo znacznik roboczy w renderze („DO SPRAWDZENIA”, „TODO”, czerwona ramka)",
    "I": "lista punktów widoczna w całości, zanim padnie mowa o punktach (punkt pojawia się, gdy o nim mówię)",
    "J": "OSTRZEŻENIE: ekran systemu > 4 s bez przybliżenia, gdy narracja mówi o konkretnym elemencie",
    "K": "odcinek: brak łącznika (wzorzec ep-8-wdrozen) przed rozdziałem albo brak chapters/inserts dla spisu Studia",
    "L": "OSTRZEŻENIE (odcinek): dziura > 30 s bez zmiany formy (wstawka, plansza, przebitka, przybliżenie, kamera↔ekran)",
    "M": "rolka z ekranem systemu: ekran u góry i twarz na dole naraz (układ `split`), nie ekran na cały pion bez twarzy",
    "N": "okładka rolki: pytanie z kontekstem rolki na pełnym kadrze (covers/v5, MK 14.12) albo klatka 0 pół na pół — ekran systemu u góry, twarz na dole",
}
RHYTHM_GAP = 30.0
CONCRETE = re.compile(r"^(\d+[\d,%/]*|klik\w*|przycisk\w*|pol[ea]|pól|kolumn\w*|zakładk\w*|filtr\w*|cen\w*|status\w*|"
                      r"ikon\w*|etykiet\w*|eksport\w*|import\w*|perspektyw\w*)$", re.I)


def episode(clip):
    """Odcinek (09.12): build/library/<id>/episode.json z eksportu odcinka — rozdziały, wstawki, teksty plansz, listy,
    zmiany formy. Bez tego pliku klip jest rolką."""
    path = LIBRARY / clip / "episode.json"
    return json.load(open(path)) if path.exists() else None


def tempo(clip):
    return 1.0 if episode(clip) else TEMPO


def chapter_connectors(clip):
    """K (MK 09.12 „tutaj są rozdziały i wstawki i to tak zawsze ma wyglądać” — ep-8-wdrozen): każdy rozdział poza
    „W tym odcinku” i „Wstęp” zaczyna się łącznikiem; spis ma chapters i inserts."""
    ep = episode(clip)
    if not ep:
        return []
    if not ep.get("chapters") or not ep.get("inserts"):
        return ["brak chapters albo inserts — Studio nie pokaże podziału odcinka"]
    out = []
    links = [i for i in ep["inserts"] if str(i.get("id", "")).startswith(("lacznik", "ins-case"))]
    for ch in ep["chapters"][2:]:
        hit = [i for i in links if abs(i["t"] - ch["t"]) <= 0.5]
        if not hit:
            out.append(f"[{int(ch['t'] // 60)}:{int(ch['t'] % 60):02d}] „{ch['title']}” bez łącznika")
    return out


def rhythm_gaps(clip):
    """L: co 15–30 s inna forma (WYTYCZNE §6a/§7, wzorzec „Oferty w 5 minut”) — dziury > 30 s jako ostrzeżenie."""
    ep = episode(clip)
    if not ep:
        return []
    marks, last_kind = [], None
    for f in ep.get("forms", []):
        if f["kind"] in ("ekran", "kamera") and f["kind"] == last_kind:
            continue   # kolejne ujęcie tego samego planu (zoom-cut) to nie zmiana formy
        marks.append(f["t"])
        last_kind = f["kind"]
    marks = sorted(set(marks + [ep.get("total", 0)]))
    # przedstawienie kanału przed pierwszym łącznikiem to stała wstawka (jak ins-intro w ep-8-wdrozen) — poza regułą rytmu
    first_conn = min([f["t"] for f in ep.get("forms", []) if f["kind"] == "łącznik"] or [0])
    return [f"[{int(a // 60)}:{int(a % 60):02d}–{int(b // 60)}:{int(b % 60):02d}] {b - a:.0f} s bez zmiany formy"
            for a, b in zip(marks, marks[1:]) if b - a > RHYTHM_GAP and b > first_conn + 0.5]
WORK_MARKER = re.compile(r"(do sprawdzenia|\btodo\b|\bfixme\b|\bzdecyduj\b|\?\?\?|⚠|\bplaceholder\b|\blorem\b)", re.I)
FACT_WORDS = re.compile(r"(płatn|licencj|enterprise|cennik|abonament|subskrypc|kosztuje|\d[\d\s]*zł\s*/\s*(mies|rok|użytk)|"
                        r"\bbezpłatn)", re.I)
FACT_FIELDS = ("text", "sub", "poster", "poster_sub", "kicker", "bottom", "num", "label", "desc", "title")
FACT_MAX_AGE_DAYS = 14


def load_examples(exclude=None):
    if not ERRORS.exists():
        return []
    rows = [json.loads(line) for line in open(ERRORS) if line.strip()]
    return [r for r in rows if r["id"] != exclude]


def transcribe_words(path):
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-ac", "1", "-ar", "16000", str(wav)], check=True)
        subprocess.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                        "--word-timestamps", "True", "--condition-on-previous-text", "False",
                        "--output-format", "json", "--output-dir", tmp], capture_output=True)
        out = Path(tmp) / "a.json"
        data = json.load(open(out)) if out.exists() else {"segments": []}
    return [{"word": w["word"].strip(), "start": round(w["start"], 2), "end": round(w["end"], 2)}
            for s in data["segments"] for w in s.get("words", [])]


def filler_text(path, words, window=8.0):
    """Transkrypcja z podpowiedzią wypełniaczy w oknach ~8 s — Whisper wtedy zapisuje yyy/eee zamiast je wygładzać.
    Granice okien w NAJDŁUŻSZEJ przerwie między słowami (okno ucięte w środku słowa = Whisper dopisuje słowo
    z domysłu i wygląda to na powtórkę — fałszywy alarm p1 08.12). Pętle („yyy, yyy, yyy…”) → „[pętla]”."""
    duration = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                    capture_output=True, text=True).stdout or 0)
    gaps = [((a["end"] + b["start"]) / 2, b["start"] - a["end"]) for a, b in zip(words, words[1:])]
    bounds, t = [0.0], 0.0
    while t + window < duration:
        near = [g for g in gaps if t + window * 0.6 < g[0] < t + window * 1.4]
        t = max(near, key=lambda g: g[1])[0] if near else t + window
        bounds.append(quietest(path, t))
    bounds.append(duration)
    out = []
    for a, b in zip(bounds, bounds[1:]):
        text = loopless(edge_check.transcribe(path, a, b, prompt=filler_scan.PROMPT))
        head = text.split()[:3]
        if a > 0 and any(FILLER_TOKEN.match(t) for t in head):
            # 09.12: wypełniacz na POCZĄTKU okna to najczęściej halucynacja wywołana podpowiedzią („Yyy, …” w prompcie)
            # — fałszywe alarmy v1 „wszyscy, yyy, krótko” i i1 „To, yyy, to jest”: w nagraniu nic tam nie ma.
            # Potwierdzenie: okno zaczęte 3 s wcześniej; wypełniacz musi się pojawić w środku tekstu.
            wider = loopless(edge_check.transcribe(path, max(0.0, a - 3.0), b, prompt=filler_scan.PROMPT))
            if not any(FILLER_TOKEN.match(t) for t in wider.split()[3:]):
                text = " ".join(t for i, t in enumerate(text.split()) if i >= 3 or not FILLER_TOKEN.match(t))
                text += " [wypełniacz na granicy okna niepotwierdzony — pominięty]"
        out.append(f"[{a:.1f}s] {text}")
    return " ".join(out)


FILLER_TOKEN = re.compile(r"^\W*(y+|e{2,}|m{2,}|u{2,}|ehm|yhm|cy)\W*$", re.I)


def quietest(path, t, before=0.3, after=0.5):
    """Granica okna w najcichszym miejscu obwiedni RMS koło przerwy Whispera, nie w samej przerwie: Whisper kończy
    słowo za wcześnie (baza błędów, przyczyna nr 1), więc „przerwa” bywa w środku końcówki słowa. v1 09.12: okno od
    7,2 s zaczynało się na „-scy” z „wszyscy” (szelest, nie głos) i Whisper z podpowiedzią zapisał to jako „Yyy”."""
    start = max(0.0, t - before)
    env = edge_check.envelope(edge_check.pcm(path, start, t + after))
    if not env:
        return t
    i = min(range(len(env)), key=lambda k: env[k])
    return start + (i + 0.5) * edge_check.WIN


def loopless(text):
    return re.sub(r"\b(\w+)(?:[,.!?]?\s+\1\b){3,}[,.!?]?", "[pętla]", text, flags=re.I)


def half_texts(path, start, end):
    mid = (start + end) / 2
    return [edge_check.transcribe(path, max(0, start - 0.25), mid), edge_check.transcribe(path, mid, end + 0.25)]


def screen_texts(clip):
    if episode(clip):
        return episode(clip).get("screen_texts", [])
    board = STORYBOARDS / f"{clip}.json"
    if not board.exists():
        return []
    texts = []

    def walk(node):
        if isinstance(node, dict):
            for key in ("label", "desc", "title", "kicker", "text", "lines", "chips", "app"):
                value = node.get(key)
                if isinstance(value, str):
                    texts.append(re.sub("<[^>]+>", " ", value))
                elif isinstance(value, list):
                    texts.extend(v for v in value if isinstance(v, str))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(json.load(open(board)).get("events", []))
    return texts


def visible_cuts(clip):
    """G: sklejki bez zmiany planu (bliżej niż ZOOM_GAP od poprzedniej) — w rolce po przyspieszeniu."""
    splices_file = LIBRARY / clip / "splices.json"
    splices = json.load(open(splices_file)) if splices_file.exists() else []
    out = []
    for prev, cur in zip(splices, splices[1:]):
        if cur - prev < ZOOM_GAP:
            out.append({"time": round(cur / tempo(clip), 2), "quote": f"sklejki {prev:.2f} i {cur:.2f} s (master) — druga bez zmiany planu"})
    return out


def stale_facts(clip, today=None):
    """H (MK 09.12, p1 „2FA płatne”): każdy tekst planszy z faktem o cenie/licencji/płatnej funkcji musi mieć wpis
    w storyboardzie `"facts": [{"text": "<fragment planszy>", "verified": "YYYY-MM-DD", "source": "…"}]`
    z datą nie starszą niż 14 dni. Brak wpisu albo starszy = FAIL (do potwierdzenia przez MK)."""
    board = STORYBOARDS / f"{clip}.json"
    if not board.exists():
        return []
    data = json.load(open(board))
    facts = data.get("facts", [])
    today = today or datetime.date.today()
    texts = []
    for node in [data.get("hook", {}), data.get("cover", {}), data.get("topic", {})] + data.get("events", []):
        # plansze i podpisy, nie wnętrze makiet (przykładowe kwoty w udawanym systemie to nie fakt o produkcie)
        texts += [re.sub("<[^>]+>|\\*", "", str(node[k])).replace("\n", " ") for k in FACT_FIELDS if isinstance(node.get(k), str)]
    out = []
    for text in sorted(set(texts)):
        if not FACT_WORDS.search(text):
            continue
        match = [f for f in facts if f.get("text", "").lower() in text.lower() or text.lower() in f.get("text", "").lower()]
        fresh = [f for f in match if (today - datetime.date.fromisoformat(f["verified"])).days <= FACT_MAX_AGE_DAYS]
        if not fresh:
            when = max((f["verified"] for f in match), default=None)
            out.append(f"„{text}” — {'weryfikacja ' + when + ' (starsza niż 14 dni)' if when else 'bez daty weryfikacji'}")
    return out


def work_markers(clip):
    """H (MK 09.12, ep-bom 3:35 „czerwony komunikat”): znacznik roboczy na planszy = FAIL."""
    return [f"„{t}” — znacznik roboczy" for t in sorted(set(screen_texts(clip))) if WORK_MARKER.search(t)]


def list_reveal(clip):
    """I (MK 09.12, uwaga 457f6f3702): lista/kroki/pozycje na planszy odsłaniane punkt po punkcie — każdy punkt ma
    własne `at` (słowo, przy którym się pojawia); lista bez tego pokazuje wszystko naraz = FAIL."""
    if episode(clip):
        return [f"lista „{li['name']}”: punkty bez odsłaniania: " + ", ".join(i["text"] for i in li["items"] if not i.get("at"))
                for li in episode(clip).get("lists", []) if not all(i.get("at") for i in li["items"])]
    board = STORYBOARDS / f"{clip}.json"
    if not board.exists():
        return []
    out = []
    for ev in json.load(open(board)).get("events", []):
        items = ev.get("items") or []
        if ev.get("type") in ("logos", "chips", "tools"):
            continue   # loga narzędzi to nie punkty omawiane po kolei
        if len(items) >= 2 and not all(isinstance(i, dict) and i.get("at") for i in items):
            out.append(f"{ev.get('type')} od „{ev.get('at')}”: {len(items)} punktów bez `at` przy każdym")
    return out


def screens_without_zoom(clip, words):
    """J (MK 09.12 „brakuje przybliżeń, jak pokazuję coś w systemie”): ekran systemu (broll) > 4 s bez `zoom`,
    a w narracji pada konkretny element (liczba, przycisk, pole, kolumna, zakładka) → ostrzeżenie.
    Odcinek: ciągi ujęć ekranu z episode.json (forms) do najbliższej zmiany formy (przybliżenie, plansza, kamera…)."""
    ep = episode(clip)
    if ep:
        out, runs, start = [], [], None
        for f in ep.get("forms", []) + [{"t": ep.get("total", 0), "kind": "koniec"}]:
            if f["kind"] == "ekran":
                start = f["t"] if start is None else start
            elif start is not None:
                runs.append((start, f["t"]))
                start = None
        for a, b in runs:
            hits = [w["word"].strip(" ,.?!").lower() for w in words if a <= w["start"] < b and CONCRETE.match(w["word"].strip(" ,.?!"))]
            if b - a > 4 and hits:
                out.append(f"[{int(a // 60)}:{int(a % 60):02d}] ekran {b - a:.0f} s bez przybliżenia, pada: {', '.join(hits[:4])}")
        return out
    board = STORYBOARDS / f"{clip}.json"
    if not board.exists():
        return []
    concrete = re.compile(r"^(\d+[\d,%]*|klik\w*|przycisk\w*|pol[ea]|kolumn\w*|zakładk\w*|filtr\w*|cen\w*|status\w*)$", re.I)
    text = [(w["start"], w["word"].strip(" ,.?!").lower()) for w in words]
    out = []
    for ev in json.load(open(board)).get("events", []):
        if ev.get("type") != "broll" or ev.get("zoom"):
            continue
        start = next((t for t, w in text if w == str(ev.get("at", "")).lower().strip(" ,.?!")), None)
        end = next((t for t, w in text if start is not None and t > start and w == str(ev.get("until", "")).lower().strip(" ,.?!")), None)
        if start is None or end is None or end - start <= 4:
            continue
        hits = [w for t, w in text if start <= t < end and concrete.match(w)]
        if hits:
            out.append(f"ekran od „{ev['at']}” ({end - start:.1f} s) bez przybliżenia, a pada: {', '.join(hits[:4])}")
    return out


def split_layout(clip, final_file):
    """M (MK 10.12: „jeżeli mamy rolki z ekranem, to musimy dzielić ekran góra-dół — u góry ekran, na dole moja postać”).
    1) storyboard: nagranie ekranu (`build/screens/…`) jako `broll` + `full` = ekran na cały pion bez twarzy → FAIL;
    2) gotowy plik: w każdym oknie `split` (czasy z kompozycji) górna ramka 190–1000 px ma treść (nie pusta),
       a w dolnej 1100–1920 px jest twarz (detektor twarzy OpenCV w co najmniej jednej z 3 klatek okna),
       cała w kadrze, z zapasem nad głową."""
    if episode(clip):
        return []
    board_file = STORYBOARDS / f"{clip}.json"
    if not board_file.exists():
        return []
    board = json.load(open(board_file))
    out = [f"ekran na cały pion bez twarzy: broll od „{ev.get('at')}” ({Path(ev.get('src_v', ev.get('src', ''))).name}) — użyj `split`"
           for ev in board.get("events", [])
           if ev.get("type") == "broll" and ev.get("full") and "build/screens/" in str(ev.get("src_v", ev.get("src", "")))
           and not str(ev.get("src", "")).endswith("-split.mp4")]
    if not any(ev.get("type") == "split" for ev in board.get("events", [])):
        return out
    comp = PROJECT / "build" / "packaging" / clip / "reels-F" / "index.html"
    if not comp.exists():
        return out + ["brak kompozycji build/packaging/<id>/reels-F/index.html — nie da się sprawdzić okien split"]
    html = comp.read_text()
    shown = dict(re.findall(r'tl\.set\("#(sp\d+)",\{opacity:1\},([\d.]+)\)', html))
    hidden = dict(re.findall(r'tl\.set\("#(sp\d+)",\{opacity:0\},([\d.]+)\)', html))
    import cv2
    import numpy as np
    # twarz z przodu albo z profilu (MK patrzy w laptopa: przy samym detektorze frontalnym okno 2,6 s wychodziło „bez twarzy”)
    detectors = [cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in
                 ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml")]
    for sid, a in shown.items():
        a, b = float(a), float(hidden.get(sid, a))
        faces, blank = 0, 0
        for t in (a + 0.6, (a + b) / 2, b - 0.3):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(final_file), "-frames:v", "1",
                                  "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
            img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            if img[190:1000].std() < 12:
                blank += 1
            low = img[1100:1920]
            found = [f for d in detectors for im in (low, cv2.flip(low, 1)) for f in d.detectMultiScale(im, 1.08, 4, minSize=(140, 140))]
            for (x, y, w, h) in found:
                if y >= 20 and y + h <= low.shape[0] - 120:   # głowa nie ucięta: zapas nad czołem, broda nad dolnym UI
                    faces += 1
                    break
        if blank:
            out.append(f"[{int(a // 60)}:{int(a % 60):02d}] okno split: pusta górna ramka w {blank}/3 klatek")
        if not faces:
            out.append(f"[{int(a // 60)}:{int(a % 60):02d}] okno split {b - a:.1f} s: nie widać twarzy w dolnej części")
    return out


def split_cover(clip, final_file):
    """N (MK 10.12: „okładki dawaj takie, żeby było pół na pół, żeby było widać system, a nie tylko moją twarz”).
    Rolka z ekranem systemu (zdarzenie `split`): storyboard ma `hook.poster_split`, a w klatce 0 gotowego pliku
    górna połowa (110–880 px) to jasny ekran systemu z treścią, w dolnej (1170–1920 px) jest twarz."""
    if episode(clip):
        return []
    # MK 14.12 („o to chodziło!”): nowy standard okładki — pełny kadr MK + pytanie z kontekstem rolki + element
    # systemu w kadrze (packaging/covers/v5 i nowsze — v6 16.12: hasło w polu x ≤ 950, Higgsfield z prawdziwej klatki). Zastępuje pół na pół z 10.12.
    anim = STORYBOARDS / f"{Path(final_file).name.split('__')[0]}.json"
    if anim.exists() and any(el.get("type") == "cover_image" and re.search(r"/covers/v([5-9]|\d{2,})/", el.get("img", ""))
                             for el in json.load(open(anim)).get("motion", {}).get("elements", [])):
        return []
    board_file = STORYBOARDS / f"{clip}.json"
    if not board_file.exists():
        return []
    board = json.load(open(board_file))
    if not any(ev.get("type") == "split" for ev in board.get("events", [])):
        return []
    out = [] if (board.get("hook") or {}).get("poster_split") else ["storyboard bez `hook.poster_split` — okładka bez ekranu systemu"]
    import cv2
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.05", "-i", str(final_file), "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return out + ["nie da się odczytać klatki 0"]
    top = img[120:870]
    if top.mean() < 150 or top.std() < 20:   # interfejs systemu = jasne tło z tekstem; twarz/ciemna plansza nie przejdzie
        out.append(f"klatka 0: w górnej połowie nie ma ekranu systemu (jasność {top.mean():.0f}, kontrast {top.std():.0f})")
    detectors = [cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in
                 ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml")]
    low = img[1170:1920]
    if not any(len(d.detectMultiScale(low, 1.08, 4, minSize=(160, 160))) for d in detectors):
        out.append("klatka 0: w dolnej połowie nie widać twarzy")
    return out


def ask_model(prompt):
    run = subprocess.run(["claude", "-p", "--model", "sonnet", "--output-format", "json", prompt],
                         capture_output=True, text=True, timeout=600)
    reply = json.loads(run.stdout)["result"] if run.stdout.strip().startswith("{") else run.stdout
    found = re.search(r"\{.*\}", reply, re.S)
    return json.loads(found.group(0))


def review(clip, words, examples=(), hints=(), screens=(), splices=(), fillers=""):
    shots = "\n".join(f"- [{e['category']}] {e['id']} {e['version']}: „{e['context']}” — przyczyna: {e['cause']}"
                      for e in examples)
    lines = " ".join(f"{w['word']}[{w['start']:.1f}]" for w in words)
    prompt = f"""Jesteś kontrolerem jakości montażu krótkich rolek (polski, mówi jedna osoba — Mateusz). Oceniasz GOTOWĄ rolkę
po transkrypcji. Zgłaszasz tylko to, co widz usłyszy jako błąd; styl mówienia, kolokwializmy i retoryczne powtórzenia
(„…nie zagląda. Zaglądasz tam…”) NIE są błędem. Błędy samego Whispera w pisowni nazw (Claude/Cloud) pomijasz.

Zasady oceny:
- Tropy z detektora są SZUMNE: transkrypcja krótkich połówek często zmyśla słowa („Dzięki.”, „Mój”). Zgłaszasz D tylko,
  gdy w transkrypcie gotowej rolki albo w tropie widać KONKRETNIE: wypełniacz (yyy, eee), powtórzoną frazę
  („tego więcej niż, używa tego więcej niż”), urwane i zaczęte od nowa słowo albo słowo rozciągnięte > 1,2 s w środku zdania.
  Pierwsze i ostatnie słowo rolki bywa rozciągnięte przez ciszę — to nie zająknięcie.
- Słowo-poprawka po przejęzyczeniu („wyboru, wyrobu”, „Materials wyrobu.”), które zostaje samo bez zdania = C.
- F: pojęcie branżowe albo etap z wyliczanki, którego nie tłumaczy ani mowa, ani TEKST NA EKRANIE (lista niżej) — w tym
  urwane, eliptyczne zdania typu „a trzeci na pozycjonowanie”. Skrót, który plansza rozwija, jest OK.
- E: zbitka, której widz nie zrozumie (np. sklejka zostawiła „Presja darmowa” zamiast „Darmowe”); zwykła literówka Whispera to nie E.
- Hook / cold open na początku: każde zdanie domknięte, hook to pytanie albo napięcie spłacane później; urwane zdanie w hooku = E (MK 09.12).
- Wątpliwość bez dowodu = ok: true (lepiej przepuścić niż zablokować rolkę zaakceptowaną przez MK).

Kategorie do oceny:
C: {CATEGORIES['C']}
D: {CATEGORIES['D']}
E: {CATEGORIES['E']}
F: {CATEGORIES['F']}

Prawdziwe błędy z wcześniejszych rolek (ucz się z nich):
{shots or '- (brak)'}

Transkrypt gotowej rolki (słowo[czas s]):
{lines}

Ta sama rolka transkrybowana z podpowiedzią wypełniaczy (okna 8 s; tu widać yyy/eee, które zwykły transkrypt wygładza;
„[pętla]” = artefakt Whispera, ignoruj): {fillers or '(brak)'}

Sklejki (czas w rolce, s): {', '.join(f'{t:.2f}' for t in splices) or 'brak'}
Tropy z detektora zająknięć (do weryfikacji — połówki to transkrypcja dwóch połówek podejrzanego słowa):
{json.dumps(list(hints), ensure_ascii=False) or '[]'}
Teksty na ekranie (plansze, podpisy): {json.dumps(list(screens), ensure_ascii=False)}

Odpowiedz WYŁĄCZNIE obiektem JSON:
{{"C": {{"ok": true/false, "time": s albo null, "quote": "cytat miejsca", "note": "krótko"}}, "D": {{...}}, "E": {{...}}, "F": {{...}}}}"""
    verdict = ask_model(prompt)
    return {"items": {k: {"ok": bool(verdict.get(k, {}).get("ok", True)), "time": verdict.get(k, {}).get("time"),
                          "quote": verdict.get(k, {}).get("quote", ""), "note": verdict.get(k, {}).get("note", "")}
                      for k in "CDEF"}}


def build(clip, final_file=None):
    ep = episode(clip)
    final_file = Path(final_file) if final_file else (Path(ep["file"]) if ep else FINAL / f"{clip}__reels-F.mp4")
    TEMPO = tempo(clip)
    edge = edge_check.check_clip(clip, with_text=False)
    words = transcribe_words(final_file)
    master = LIBRARY / clip / "master.mp4"
    hits, _ = filler_scan.scan(master)
    hints = [{"czas_master": round(t, 2), "czas_rolka": round(t / TEMPO, 2), "rodzaj": kind, "cytat": quote,
              **({"połówki": half_texts(master, t, t + 1.2)} if "słow" in kind else {})} for t, kind, quote in hits]
    splices = [round(t / TEMPO, 2) for t in json.load(open(LIBRARY / clip / "splices.json"))]
    sense = review(clip, words, load_examples(exclude=clip), hints, screen_texts(clip), splices, filler_text(final_file, words))
    a_fails = [f for f in edge["fail"] if "B)" not in f]
    b_fails = [f for f in edge["fail"] if "B)" in f]
    g = visible_cuts(clip)
    items = {"A": {"ok": not a_fails, "quote": "; ".join(a_fails), "time": None, "note": "edge_check"},
             "B": {"ok": not b_fails, "quote": "; ".join(b_fails), "time": None, "note": "edge_check"},
             **sense["items"],
             "G": {"ok": not g, "quote": "; ".join(x["quote"] for x in g), "time": g[0]["time"] if g else None,
                   "note": "zoom-cut albo przebitka z rysunkiem (WYTYCZNE §2)"},
             "H": {"ok": not (h := stale_facts(clip) + work_markers(clip)), "quote": "; ".join(h), "time": None,
                   "note": "fakt na planszy → storyboard „facts” z datą weryfikacji ≤ 14 dni; zero znaczników roboczych (MK 09.12)"},
             "I": {"ok": not (li := list_reveal(clip)), "quote": "; ".join(li), "time": None,
                   "note": "punkt listy pojawia się, gdy o nim mówię; reszta rozmyta (MK 09.12)"},
             # J to ostrzeżenie: nie blokuje, ale idzie do raportu
             "J": {"ok": True, "warn": (j := screens_without_zoom(clip, words)), "quote": "; ".join(j), "time": None,
                   "note": "ostrzeżenie — przybliżenie na element, o którym mówię (MK 09.12)"},
             "M": {"ok": not (sp := split_layout(clip, final_file)), "quote": "; ".join(sp), "time": None,
                   "note": "rolka z ekranem = ekran u góry, twarz na dole (MK 10.12, WYTYCZNE §7, KATALOG `split`)"},
             "N": {"ok": not (cv := split_cover(clip, final_file)), "quote": "; ".join(cv), "time": 0.0 if cv else None,
                   "note": "okładka pół na pół: system u góry, twarz na dole (MK 10.12, WYTYCZNE §7, KATALOG `poster_split`)"},
             **({"K": {"ok": not (k := chapter_connectors(clip)), "quote": "; ".join(k), "time": None,
                       "note": "łącznik przed każdym rozdziałem jak ep-8-wdrozen, chapters+inserts w spisie (MK 09.12)"},
                 "L": {"ok": True, "warn": (r := rhythm_gaps(clip)), "quote": "; ".join(r), "time": None,
                       "note": "ostrzeżenie — rytm co 15–30 s (WYTYCZNE §6a)"}} if ep else {})}
    return {"id": clip, "file": str(final_file.relative_to(PROJECT)) if final_file.is_relative_to(PROJECT) else str(final_file),
            "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "ok": all(i["ok"] for i in items.values()), "items": items, "transcript": words, "hints": hints}


def save(result):
    QA.mkdir(exist_ok=True)
    (QA / f"{result['id']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")


def show(result):
    print(f"{'✓' if result['ok'] else '✗'} {result['id']}" + (" (wyjątek: " + result["override"]["reason"] + ")" if result.get("override") else ""))
    for key, item in result["items"].items():
        if not item["ok"]:
            print(f"   {key} {CATEGORIES[key]}: {item.get('time')} s — {item['quote']} {item.get('note', '')}")
        elif item.get("warn"):
            print(f"   uwaga {key}: " + "; ".join(item["warn"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--file")
    ap.add_argument("--override", help="ręczny wyjątek: powód (zapisany w qa/<id>.json)")
    ap.add_argument("--by", default="Mateusz")
    a = ap.parse_args()
    for clip in a.clips:
        if a.override:
            path = QA / f"{clip}.json"
            result = json.load(open(path)) if path.exists() else {"id": clip, "items": {}, "ok": False}
            result["override"] = {"reason": a.override, "by": a.by, "at": datetime.datetime.now().isoformat(timespec="seconds")}
        else:
            result = build(clip, a.file)
        save(result)
        show(result)


if __name__ == "__main__":
    main()
