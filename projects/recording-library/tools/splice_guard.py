#!/opt/homebrew/bin/python3.13
"""Szybka kontrola sklejek PRZED renderem (14.12.2026, MK: „czemu to nie przechodzi kontroli za pierwszym razem”).

Wąskie gardło, które to usuwa: cięcie sprawdzaliśmy dopiero w B2/B3 na gotowym filmie — 35 min na jedną poprawkę,
a krawędź dociągana do „najcichszego okna” lądowała w dołku MIĘDZY SYLABAMI („jest | źliwe” zamiast „możliwe”,
VacuActiv v14). Tu każda sklejka idzie w sekundy, na nagraniu źródłowym:

1. snap_to_silence() — krawędź tylko w PRAWDZIWEJ ciszy: ciągły odcinek ≥ 40 ms poniżej progu liczonego z otoczenia
   (max(szum + 12 dB, mowa − 30 dB)). Dołek −48 dB w środku słowa przy mowie −25 dB to NIE jest cisza.
2. edges() — B1 lokalnie: po stronie, która ZOSTAJE, 30 ms przy krawędzi musi być ciszą (inaczej ucinamy głoskę).
3. listen() — odsłuch samego połączenia: 2 s przed + 2 s po, Whisper z podpowiedzią wypełniaczy. FAIL, gdy słowo
   przy sklejce nie zgadza się z transkrypcją źródła (ucięta sylaba) albo słychać „eee/yyy/mmm”.
   Wynik zapisany w pamięci podręcznej po (krawędź, krawędź) — kolejna runda słucha tylko NOWYCH sklejek.

Użycie z kodu: episode_recut.py --check, rough_cut.py --check. Wynik: lista problemów; pusta = można renderować.
"""
import difflib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

SR = 16000
FRAME = 0.02            # okno RMS
HOP = 0.01              # krok RMS
MIN_SILENCE = 0.04      # krótszy dołek to przerwa między sylabami, nie cisza
KEEP_GUARD = 0.03       # tyle po stronie, która zostaje, musi być ciszą
CONTEXT = 2.0           # odsłuch połączenia: tyle przed i po
MID = 0.10              # środek słowa musi leżeć tyle w części zostającej (znaczniki Whispera są zgrubne)
MODEL = "mlx-community/whisper-large-v3-turbo"
FILLER = re.compile(r"^(e{2,}h?|y{2,}|m{2,}|hm+|eh|yh)$")


def pcm(source, start, end):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.0, start):.3f}", "-to", f"{end:.3f}",
                          "-i", str(source), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def profile(source, start, end):
    """[(środek okna, dB)] co HOP s."""
    start = max(0.0, start)
    x = pcm(source, start, end)
    w, h = int(SR * FRAME), int(SR * HOP)
    return [(start + i / SR + FRAME / 2, 20 * np.log10(np.sqrt(np.mean(x[i:i + w] ** 2)) + 1e-9))
            for i in range(0, max(0, len(x) - w), h)]


def threshold(rows):
    db = np.array([d for _, d in rows])
    return max(np.percentile(db, 10) + 12, np.percentile(db, 90) - 30)


def silences(rows, thr):
    out, begin = [], None
    for t, d in rows + [(rows[-1][0] + HOP, 0.0)] if rows else []:
        if d < thr:
            begin = t if begin is None else begin
        elif begin is not None:
            if t - begin >= MIN_SILENCE:
                out.append((begin, t - HOP))
            begin = None
    return out


def snap_to_silence(source, t, reach=0.35):
    """Najbliższy punkt w prawdziwej ciszy w ±reach wokół t. (punkt, czy_znaleziono)."""
    rows = profile(source, t - 3.0, t + 3.0)
    if not rows:
        return t, False
    thr = threshold(rows)
    near = [r for r in silences(rows, thr) if r[1] >= t - reach and r[0] <= t + reach]
    if not near:
        return round(t, 3), False
    a, b = min(near, key=lambda r: 0 if r[0] <= t <= r[1] else min(abs(r[0] - t), abs(r[1] - t)))
    # w środku ciszy zostajemy; poza nią — wchodzimy w ciszę z zapasem KEEP_GUARD (albo jej środek, gdy krótka)
    if a + KEEP_GUARD <= t <= b - KEEP_GUARD:
        return round(t, 3), True
    if b - a < 2 * KEEP_GUARD:
        return round((a + b) / 2, 3), True
    return round(min(max(t, a + KEEP_GUARD), b - KEEP_GUARD), 3), True


def edges(source, joins):
    """B1 lokalnie: joins = [(koniec_zostającego, początek_zostającego)] w czasie źródła."""
    problems = []
    for out_t, in_t in joins:
        for t, side, lo, hi in ((out_t, "koniec przed sklejką", out_t - KEEP_GUARD, out_t),
                                (in_t, "początek po sklejce", in_t, in_t + KEEP_GUARD)):
            rows = profile(source, t - 3.0, t + 3.0)
            if not rows:
                continue
            thr = threshold(rows)
            loud = max((d for x, d in rows if lo - HOP / 2 <= x <= hi + HOP / 2), default=-120)
            if loud >= thr:
                problems.append(dict(level="warn", kind="krawędź w mowie", margin=round(loud - thr, 1), join=[out_t, in_t], at=round(t, 3),
                                     note=f"{side} {t:.2f} s: {loud:.0f} dB przy progu ciszy {thr:.0f} dB — ucięta głoska"))
    return problems


def looped(words):
    """Whisper na krótkim kawałku potrafi się zapętlić („tada tada tada…”) — wtedy wynik nic nie mówi."""
    if len(words) < 8:
        return False
    counts = {}
    for w in words:
        counts[norm(w[0])] = counts.get(norm(w[0]), 0) + 1
    return max(counts.values()) / len(words) >= 0.5


def fold(word):
    return word.translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))


def norm(word):
    return re.sub(r"[^\wąćęłńóśźż]", "", word.lower())




def transcribe(audio):
    import mlx_whisper
    out = mlx_whisper.transcribe(audio, path_or_hf_repo=MODEL, language="pl", word_timestamps=True,
                                 initial_prompt="Eee, yyy, mmm, no, więc.", condition_on_previous_text=False)
    return [(w["word"].strip(), w["start"], w["end"]) for s in out["segments"] for w in s.get("words", [])]


def listen(source, joins, cache_path):
    """Odsłuch obu stron każdej sklejki: strona, która zostaje, transkrybowana SAMA (tak brzmi w filmie) i w naturalnym
    nagraniu (z tym, co wycinamy). Słowo słyszane tylko w wersji po cięciu („źliwe” zamiast „możliwe”) = ucięta
    sylaba; „eee/yyy/mmm” w 0,6 s przy sklejce = wypełniacz. Wynik w pamięci podręcznej — kolejna runda słucha tylko
    nowych sklejek."""
    cache_path = Path(cache_path)
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    problems, fresh = [], 0
    for out_t, in_t in joins:
        key = f"{out_t:.3f}|{in_t:.3f}"
        if key not in cache:
            cache[key] = dict(
                before=transcribe(pcm(source, out_t - CONTEXT, out_t)),
                before_natural=transcribe(pcm(source, out_t - CONTEXT, out_t + 1.5)),
                after=transcribe(pcm(source, in_t, in_t + CONTEXT)),
                after_natural=transcribe(pcm(source, in_t - 1.5, in_t + CONTEXT)))
            fresh += 1
        c = cache[key]
        for side, cut_words, natural, edge in (("przed", c["before"], c["before_natural"], lambda w: w[2] > CONTEXT - 0.6),
                                               ("po", c["after"], c["after_natural"], lambda w: w[1] < 0.6)):
            natural_words = {norm(w[0]) for w in natural}
            close = [w for w in cut_words if edge(w)]
            fillers = [w[0] for w in close if FILLER.match(norm(w[0]))]
            if fillers:
                problems.append(dict(level="warn", kind="wypełniacz przy sklejce", join=[out_t, in_t], at=out_t if side == "przed" else in_t,
                                     note=f"{side} sklejką: „{' '.join(fillers)}” — …{' '.join(w[0] for w in cut_words)}…"))
            # słowa naturalnego nagrania, które leżą w części ZOSTAJĄCEJ, a po cięciu ich nie słychać (Whisper pomija
            # urwane „nie jest możliwe” zamiast zapisać „źliwe” — VacuActiv v14)
            # Wyrównanie słów: część po cięciu = koniec (po) / początek (przed) naturalnego nagrania. Słowa naturalnego
            # nagrania między wyrównaniem a sklejką, które choć trochę leżą w części zostającej — a po cięciu ich nie
            # słychać — zostały ucięte. Znaczniki Whispera są tu tylko zgrubne (±0,3 s), więc decyduje wyrównanie.
            a_n = [fold(norm(w[0])) for w in natural]
            a_c = [fold(norm(w[0])) for w in cut_words]
            blocks = [blk for blk in difflib.SequenceMatcher(None, a_n, a_c, autojunk=False).get_matching_blocks()
                      if blk.size]
            if side == "po":
                first = blocks[0].a if blocks else len(a_n)
                gap = [i for i in range(first) if (natural[i][1] + natural[i][2]) / 2 > 1.5 + MID]
            else:
                last = blocks[-1].a + blocks[-1].size if blocks else 0
                gap = [i for i in range(last, len(a_n)) if (natural[i][1] + natural[i][2]) / 2 < CONTEXT - MID]
            lost = [natural[i][0] for i in gap if len(a_n[i]) >= 3 and not FILLER.match(a_n[i])
                    and max((difflib.SequenceMatcher(None, a_n[i], x).ratio() for x in a_c if x), default=0) < 0.6]
            if looped(cut_words) or looped(natural):
                problems.append(dict(level="warn", kind="odsłuch nieczytelny (Whisper się zapętlił)", join=[out_t, in_t],
                                     at=out_t, note=f"{side} sklejką — posłuchaj sam"))
                continue
            if lost:
                problems.append(dict(level="fail", kind="zgubione/ucięte słowo przy sklejce", join=[out_t, in_t],
                                     at=out_t if side == "przed" else in_t,
                                     note=f"{side} sklejką nie słychać „{' '.join(lost)}” — po cięciu: "
                                          f"…{' '.join(x[0] for x in cut_words)}… | naturalnie: "
                                          f"…{' '.join(x[0] for x in natural)}…"))
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return problems, fresh


def joins_of(ranges):
    """Zakresy [(od, do)] w czasie źródła → sklejki [(koniec, następny początek)]."""
    return [(round(ranges[i][1], 3), round(ranges[i + 1][0], 3)) for i in range(len(ranges) - 1)]


def accept(problems, exceptions):
    """Wyjątki po odsłuchu: [(czas sklejki w źródle, powód)] — FAIL tej sklejki staje się ostrzeżeniem z powodem.
    Powód ma mówić, co słychać naprawdę (jak --override w qa_review), np. „Whisper: Chagipity = ChatGPT, całe”."""
    for p in problems:
        for t, why in exceptions:
            if p.get("level") == "fail" and min(abs(p["join"][0] - t), abs(p["join"][1] - t)) < 0.25:
                p.update(level="warn", kind=f"wyjątek po odsłuchu ({p['kind']})", note=f"{why} | {p['note']}")
    return problems


def report(problems, label):
    """FAIL (kod 1) = słowo zgubione przy sklejce — popraw przed renderem (albo odsłuchaj 4 s i zapisz wyjątek).
    Ostrzeżenia: krawędź w mowie (w płynnej mowie bywa nieunikniona — 10 najgłośniejszych), wypełniacz, nieczytelne."""
    fails = [p for p in problems if p.get("level") == "fail"]
    edges_in_speech = sorted((p for p in problems if p["kind"] == "krawędź w mowie"), key=lambda p: -p["margin"])
    other = [p for p in problems if p.get("level") != "fail" and p["kind"] != "krawędź w mowie"]
    for p in fails:
        print(f"   ✗ {p['kind']}: sklejka {p['join'][0]:.2f}→{p['join'][1]:.2f} — {p['note'][:300]}")
    for p in other + edges_in_speech[:10]:
        print(f"   ⚠ {p['kind']}: sklejka {p['join'][0]:.2f}→{p['join'][1]:.2f} — {p['note'][:300]}")
    tail = f"ostrzeżeń {len(other)}, krawędzi w mowie {len(edges_in_speech)} (pokazane najgłośniejsze)"
    if fails:
        print(f"✗ {label}: {len(fails)} zgubionych słów przy sklejkach — popraw przed renderem; {tail}")
        return 1
    print(f"✓ {label}: bez zgubionych słów przy sklejkach; {tail}")
    return 0
