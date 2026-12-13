"""Rolki z odcinka 14 (BOM, 02.12): B1 tkanina poza BOM-em, B2 Excel po niemiecku 16/16, B3 ile pól na start.

Ten sam tor co export_library_clips.py (partia 2, standard v4): zakresy w czasie źródła → skaner zająknięć
→ SRC_CUTS (granice z RMS) → skracanie pauz z sygnału → master 16:9 + words.json + splices.json
+ wpis w data/external-clips.json. Do tego ekrany systemu na cały pion z nagrania E2 (bom3 = E2 + 665 s).

Użycie: python3 odcinek14_rolki.py <worktree recording-library> scan|export|screens [KOD…]
Źródła tylko czytane.
"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import render_pion as rp
import export_library_clips as ex

BOM = rp.ROOT / "BOM moduł w firmie produkujacej meble"
rp.SRC["bom4"] = BOM / "bom4.mov"
E2 = BOM / "Ekran nagrany" / "cursorful-video-1795983395344.mp4"
E2_OFFSET = 665.0
rp.CROP["bom4"] = (0.53, 0.04, 0.80)
rp.CROP["bom3"] = (0.53, 0.04, 0.80)
SOURCE_KEY = "o14"

# bom4 0–30 s: Whisper zmyślił „zbierajmy…” — słowa haka z ponownej transkrypcji wycinka (mlx large-v3-turbo)
BOM4_HOOK = [("Klient", 28.18, 29.14), ("przysyła", 29.14, 29.50), ("Excela", 29.50, 29.92), ("z", 29.92, 30.10),
             ("zamówieniem", 30.10, 30.72), ("po", 30.72, 31.06), ("niemiecku.", 31.06, 31.50),
             ("18", 42.45, 42.96), ("pozycji,", 42.96, 43.80), ("każda", 43.80, 44.58), ("nazwana", 44.58, 44.98),
             ("po", 44.98, 45.18), ("swojemu.", 45.18, 45.70)]

CLIPS = {
    "B1": dict(title="Tkanina nie wchodzi do BOM-u: 200 poduszek za niecałe 8 czy 5 tys.", parts=[
        # 13.12 B2/B3 C: samotne „wyrobu.” po wyciętym „wyboru,” (połówki: 449,4–451,62 „…Materials wyboru.”, 451,66–452,9 „wyrobu”)
        # → koniec na „materials”, dołek 450,68–450,72 −49 dB
        ("bom3", 447.60, 450.70),     # Tkanina nie wchodzi do bill of materials.
        ("bom3", 454.10, 461.62),     # Wyrób wie tylko… przy tworzeniu zamówienia.
        ("bom3", 470.30, 472.52),     # Popatrz na jedną poduszkę.   (bez „Materiał… kosztuje 23 zł”)
        ("bom3", 475.56, 480.36),     # Tkanina idzie 0,55 metra. Czas pracy…
        ("bom3", 480.40, 494.02),     # Dlaczego tak? … różniącej się tylko kolorem.
        # 13.12 B2 E/D: urwany warunek „jeżeli np. dla 200 sztuk bez tkaniny mamy użyć tych materiałów,” wypada;
        # start w ciszy 1451,50–1452,08 (dołek −61,6 dB przy 1452,04)
        ("bom3", 1452.06, 1454.94),   # No to powiedzmy, że jak wybierzemy tkaninę premium,   (13.12 B1: koniec w ciszy 1454,94 −69,6 dB; 1454,62 −20 dB i 1454,72 ogon −48 dB)
        ("bom3", 1457.24, 1460.22),   # ona będzie tutaj kosztowała (ponad) niecałe 8 tysięcy.
        ("bom3", 1460.22, 1461.56),   # Wybierzemy inną tkaninę,
        ("bom3", 1465.60, 1471.40),   # tu już mamy niecałe 5 tysięcy, bo tkanina definiuje…
    ]),
    "B2": dict(title="Excel po niemiecku: 16 na 16 pozycji dopasowanych", parts=[
        ("bom4", 28.20, 31.60),       # Klient przysyła Excela z zamówieniem po niemiecku.
        ("bom4", 42.42, 45.72),       # 18 pozycji, każda nazwana po swojemu.  (drugie podejście)
        ("bom4", 58.95, 62.95),       # Ile metrów tkaniny potrzebujesz na to zamówienie?
        ("bom3", 689.62, 696.22),     # Wybieramy sobie klienta… pod każdego klienta.
        ("bom3", 726.55, 729.30),     # Klikamy importuj i dopasuj.
        ("bom3", 735.80, 739.25),     # I widzimy, że system zaczyna rozpoznawać produkty.
        ("bom3", 741.80, 751.50),     # 16 na 16 rozpoznał… łatwiej mu było dopasować.  (bez „Jest tutaj wyłącznie 16 i”)
        ("bom3", 762.05, 769.40),     # Możemy też poprawić ewentualną tkaninę, bo… sand została tkanina wybrana
        ("bom3", 773.42, 776.30),     # Tutaj została do piaskowej, czyli prawidłowo.
        ("bom3", 1752.56, 1764.20),   # Tu inny klient, dwie pozycje na czerwono… zostawia decyzję człowiekowi.
    ]),
    "B3": dict(title="Ile pól na start? Specyfikacja zamiast migracji po roku", parts=[
        ("bom3", 1240.10, 1248.67),   # raz, dwa… osiem pól, ty możesz mieć… od czego potrzebujesz   (bez „Tutaj… nie wiem,” i „i znowu”)
        ("bom3", 1249.16, 1255.62),   # to, że masz na początku trzy… najlepiej przewidzieć to
        ("bom3", 1256.62, 1268.50),   # o wiele szybciej do tego dojść… system, który funkcjonuje rok,   (bez pierwszego „o wiele szybciej”)
        ("bom3", 1268.80, 1281.26),   # jest to możliwe… architekturę systemu,
        # 13.12 B2 E: „wyciągnąć przed.” urwane → zdanie z dokończeniem „i wiedzieć, jakie pozycje… będą się miały znaleźć”
        ("bom3", 1281.28, 1308.70),   # więc tutaj to jest to kluczowe… wyciągnąć przed i wiedzieć… znaleźć, i oczywiście   # 08.12: koniec w dołku po „potrzebne” (1308,66), przed wdechem „I teraz tak”   # oczywiście też tu trzeba znaleźć granice… czy to będzie potrzebne.
    ]),
    # 10.12 (MK): rolki w układzie ekran-góra / MK-dół, kąt „łatwość budowy, gotowe 80%, POKAZUJĘ” — granice w dołkach RMS
    "S1": dict(title="Pokazuję: Excel klienta po niemiecku, 16 na 16 dopasowanych", parts=None),   # = części B2 (zweryfikowane)
    "S2": dict(title="Pokazuję, co Open Mercato daje od ręki: filtry, zakładki, logi, eksport", parts=[
        ("bom3", 1149.47, 1163.95),   # To co jest świetne… dostajecie możliwość gotowych filtrów… z różnymi opcjami.
        ("bom3", 1173.70, 1179.22),   # Też fajną opcją jest tak zwane perspektywy. Dostosowujemy sobie kolumny, które chcemy widzieć.   (B3 10.12 F: pojęcie bez wyjaśnienia; koniec w dołku 1179,20 −51 dB)
        ("bom3", 1013.95, 1021.80),   # dostajemy od razu takie zakładki jak adresy, korekty, wysyłki, płatności, zwroty, historie,
        ("bom3", 1584.70, 1596.76),   # Logi, czyli coś, co pokazuje nam, co się kiedy działo… wszystkie akcje są dosłownie zapisywane
        ("bom3", 1207.20, 1224.45),   # Tutaj macie… wyeksportowania od CSV do Markdown… więc naprawdę sporo tutaj rzeczy już jest gotowych.
    ]),
    "S3": dict(title="Pokazuję: agent dokłada zakładkę zamówień w karcie klienta", parts=[
        ("bom3", 1927.45, 1936.40),   # Na koniec coś, co klienci pytają mnie na każdym spotkaniu. Chcę wejść w kartę klienta i widzieć, co u niego było zamawiane.
        ("bom3", 1971.90, 1980.05),   # 10.12 B2 G: bez „Teraz” — pauza 1971,32–1971,98 po nim dawała sklejkę 0,58 s po poprzedniej (skok głowy)   # chciałbym, żeby w karcie klienta było widać zamówienia, jakie ten klient zrealizował.
        ("bom3", 2013.10, 2014.10),   # zlecam   (dołek 2012,85–2013,16; koniec = cięcie z odcinka)
        ("bom3", 2014.95, 2020.05),   # mojemu agentowi to, aby mógł tę pracę wykonać   (2014,10–2014,95 = „eee”, transkrypcja w połówkach)
        ("bom3", 2158.44, 2169.50),   # Już nasz agent zaktualizował nasz serwer… listę tych rzeczy. Ile zamówień,   (granice z odcinka v3)
        ("bom3", 2169.78, 2170.70),   # jakiej sumie,
        ("bom3", 2171.70, 2175.70),   # ile sztuk. Mamy z ostatnich 30 dni, z 90, z 12 miesięcy.
        ("bom3", 2193.00, 2199.20),   # Kto te rzeczy będzie widział… to też zależy od Was, bo możemy je ograniczyć rolami
    ]),
}

# S1 = części B2, ale końce dwóch części przesunięte w ciszę (edge_check 10.12: 729,30 ogon „dopasuj” −39 dB,
# 769,40 bez ciszy — mowa do 769,46, cisza 769,80–769,94)
CLIPS["S1"]["parts"] = [(src, a, {729.30: 729.50, 769.40: 769.86}.get(b, b)) for src, a, b in CLIPS["B2"]["parts"]]

# Pełny transkrypt bom3.json jest ok. 0,22 s przed dźwiękiem (sprawdzone w 6 miejscach: „Tkanina”, „16”, „tu”, „rok”…).
# Czasy słów biorę ze świeżej transkrypcji wycinków (mlx large-v3-turbo), cache w transkrypt/o14/.
FRESH = [("bom3", 445, 462), ("bom3", 466, 496), ("bom3", 1440, 1472), ("bom4", 27, 33), ("bom4", 41, 47),
         ("bom4", 57.5, 63.5), ("bom3", 688, 697), ("bom3", 725, 752), ("bom3", 760, 777), ("bom3", 1750, 1765),
         ("bom3", 1237, 1272), ("bom3", 1272, 1310),
         ("bom3", 1147, 1165), ("bom3", 1171.5, 1180), ("bom3", 1205, 1226), ("bom3", 1011, 1023), ("bom3", 1582.5, 1598),
         ("bom3", 1925, 1937), ("bom3", 1968.5, 1981), ("bom3", 2012, 2021), ("bom3", 2156, 2177), ("bom3", 2191, 2200.5)]
FRESH_DIR = rp.HERE / "transkrypt" / "o14"


def fresh(src, a, b):
    FRESH_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"{src}-{a}-{b}".replace(".", "_")
    js = FRESH_DIR / f"{stem}.json"
    if not js.exists():
        wav = FRESH_DIR / f"{stem}.wav"
        rp.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", str(rp.SRC[src]), "-ac", "1", "-ar", "16000", str(wav)])
        rp.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                "--word-timestamps", "True", "--output-format", "json", "--output-dir", str(FRESH_DIR)])
        wav.unlink()
    d = json.load(open(js))
    return [dict(word=w["word"], start=round(w["start"] + a, 3), end=round(w["end"] + a, 3)) for s in d["segments"] for w in s["words"]]


# zająknięcia: granice z obwiedni RMS + transkrypcji wycinka w połówkach (wpisy po weryfikacji)
ex.SRC_CUTS.update({
    "B1": [dict(cut=(1458.24, 1458.78), why="kosztowała ponad niecałe → kosztowała niecałe")],
    "B2": [dict(cut=(61.27, 61.78), why="potrzebujesz na to, żeby na to zamówienie → potrzebujesz na to zamówienie")],
    # 13.12 B2 C/E: „porobić pewnego sposobu migrację” = zbitka bez sensu → całe „trzeba porobić pełen… pewnego sposobu migrację,”
    # wypada (dołki 1270,90–1270,92 −49 dB po „bo” | 1275,12–1275,18 −56…−66 dB przed drugim „trzeba”); B3 D: wtrącone „tak,”
    "B3": [dict(cut=(1266.72, 1267.02), why="bazę, która, albo system → bazę albo system (13.12 B3 D; połówki 1266,76–1267,02 „która”, dołki −54 | −34 dB)"),
           dict(cut=(1262.02, 1262.48), why="specyfikacji… (cisza 0,5 s) wwww Open → specyfikacji w Open (13.12 B3 D: „w” 1,0 s; cisza −51…−66 dB, „w” bez dołka do „Open”, więc zostaje)"),
           dict(cut=(1253.22, 1253.78), why="do sześciu, tak, ale → do sześciu, ale (dołki −57,8 | −47,2 dB)"),
           dict(cut=(1270.90, 1275.16), why="bo trzeba porobić pełen… pewnego sposobu migrację, trzeba te dane → bo trzeba te dane"),
           # 13.12 B1: cięcie 1276,60–1277,00 startowało w środku przeciągniętego „zzz” (−23,7 dB, bez dołka do „mienić”) — „zzzmienić” zostaje w całości
           # MK 08.12: „to »informacji« można uciąć, żeby było tylko »architektura systemu«” — autokorekta, tniemy 1. próbę;
           # granice: „zmienić” | „architekturę” = 1277,77 (dołek RMS −42 dB, transkrypcja w połówkach), cisza 1279,02–1279,42
           dict(cut=(1277.77, 1279.36), why="zmienić architekturę informacji, architekturę systemu → zmienić architekturę systemu"),
           dict(cut=(1280.10, 1280.54), why="architekturę, przepraszam, systemu → architekturę systemu (13.12 B1: start w dołku 1280,54 −38,6 dB, nie 1280,60 −24,5 dB)")],
})
# S1 = B2, ale falstart w dołkach z odcinka v3 (MK v2j [1:06] „urywa nagle”: 61,78 nie było w dołku → 61,45 | 62,08)
ex.SRC_CUTS["S1"] = [dict(cut=(61.45, 62.08), why="potrzebujesz na to, żeby na to zamówienie → potrzebujesz na to zamówienie (dołki z odcinka v3)"),
                     # B2 qa_review 10.12: „tkaninę. eee… Tak, bo” — „eee” 765,30–765,83 (połówki: „Um…”), dołki 765,10 (−52 dB) | 766,19 (−50 dB)
                     dict(cut=(765.10, 766.50), why="tkaninę. eee… Tak, bo → tkaninę, bo (B3 10.12: „Tak” po „eee” to ten sam wypełniacz; dołek 766,49–766,51 −33 dB)")]
ex.SRC_CUTS["S2"] = [dict(cut=(1217.22, 1217.97), why="ale wszystkich, całej bazy → ale całej bazy (autokorekta; cisza −60 dB po oddechu 1217,04–1217,13, dołek −52 dB przed „całej”)"), dict(cut=(1020.40, 1020.88), why="zwroty, tak, historie → zwroty, historie (B3 10.12; „tak” 1020,58–1020,72 — wycinek 1020,3–1021,0: „Tak.”; „zwroty” kończy się 1020,10)")]
ex.CROP_FIX.update({})
# bom3/bom4: szum pokoju (wentylator) ok. −50 dB z pikami ponad −42 dB — silencedetect z −42 dB nie widział pauz
# (np. „Klikamy … importuj” 0,5 s). Mowa ma średnio −18 dB, więc −33 dB łapie ciszę bez zjadania spółgłosek.
ex.SILENCE_DB = -33

# poprawki napisów (Whisper): sekwencje jak w render_pion.FIX_SEQ
rp.FIX_SEQ.extend([
    (("0", "55"), ("0,55", "")),
    (("wybieramy", "sobie", "klienta"), ("Wybieramy", "sobie", "klienta")),
    (("klikamy", "importuj"), ("Klikamy", "importuj")),
    (("100", "", "dopasowania"), ("100%", "", "dopasowania")),
    (("możemy", "też", "poprawić"), ("Możemy", "też", "poprawić")),
    (("san", "została"), ("„sand”", "została")), (("sand", "została"), ("„sand”", "została")),
    (("oczywiście", "też", "tu", "trzeba"), ("Oczywiście", "też", "tu", "trzeba")),
])


def words_for(src, s, e):
    ws = [w for x, a, b in FRESH if x == src and a < e and s < b for w in fresh(src, a, b) if a <= w["start"] < b]
    if src == "bom4" and s < 46:   # „18” w drugim podejściu: Whisper rozciąga go na ciszę przed nim
        ws = [dict(word=w, start=a, end=b) for w, a, b in BOM4_HOOK]
    ws = [dict(w, **WORD_TIME_FIX.get((src, w["start"]), {})) for w in ws]
    return [dict(w) for w in ws if s - 0.05 <= w["start"] < e - 0.06]


# Whisper przesunął słowo na ciszę/wtrącenie obok — czasy z RMS i transkrypcji wycinka
WORD_TIME_FIX = {("bom3", 1280.02): dict(start=1279.44, end=1280.08),   # „architekturę” przed „przepraszam”
                 ("bom3", 1971.36): dict(start=1972.00, end=1972.44),
                 ("bom3", 1019.5): dict(start=1019.48, end=1020.10), ("bom3", 1020.56): dict(start=1021.02, end=1021.58),   # S2 „zwroty” / „historie” wokół wyciętego „tak” (RMS)   # S3 „chciałbym” po pauzie (RMS: głos od 1972,00)
                 ("bom3", 1752.44): dict(start=1752.58, end=1752.70),
                 # 13.12 B1 start „No to powiedzmy” (Whisper wciągnął ciszę 1451,50–1452,08 w „no”) — czasy z RMS
                 ("bom3", 1451.64): dict(start=1452.10, end=1452.22), ("bom3", 1452.18): dict(start=1452.28, end=1452.46),
                 ("bom3", 1452.36): dict(start=1452.56, end=1452.92),
                 ("bom3", 450.58): dict(start=450.76, end=451.50),   # 13.12 „wyboru,” za końcem części B1 (głos od 450,76) — nie wchodzi do napisów
                 # 10.12 rolki S2/S3: Whisper doklejał ciszę przed pierwszym słowem części — start z obwiedni RMS
                 ("bom3", 1013.82): dict(start=1014.12, end=1014.72), ("bom3", 1584.62): dict(start=1584.80, end=1585.22),
                 ("bom3", 1927.36): dict(start=1927.77, end=1927.92), ("bom3", 1173.48): dict(start=1173.80, end=1173.96), ("bom3", 1173.5): dict(start=1173.80, end=1173.96),
                 ("bom3", 2012.74): dict(start=2013.22, end=2013.86), ("bom3", 2013.86): dict(start=2014.97, end=2015.60),
                 # „jakie,” (wycięte w odcinku 2169,50–2169,78) i sklejone „ile… ile” — czasy z RMS
                 ("bom3", 2169.34): dict(start=2169.58, end=2169.72), ("bom3", 2169.58): dict(start=2169.82, end=2170.02),
                 ("bom3", 2169.88): dict(start=2170.04, end=2170.45), ("bom3", 2170.70): dict(start=2171.76, end=2171.92),
                 ("bom3", 2019.94): dict(start=2020.42, end=2020.62), ("bom3", 1596.68): dict(start=1596.84, end=1596.90)}   # „tu” po wyciętym „A”   # „architekturę” przed „przepraszam”


def segs_for(code):
    return [(src, s, e, words_for(src, s, e)) for src, s, e in CLIPS[code]["parts"]]


# Słowa po cięciu ustawione ręcznie tam, gdzie Whisper skleił powtórzenie (czasy z RMS)
AFTER_CUT_WORDS = {
    ("S2", 1217.97): [dict(word="całej", start=1218.00, end=1218.36)],
    ("S1", 766.50): [dict(word="bo", start=766.52, end=766.58),
                        dict(word="widzimy,", start=766.59, end=767.03)],   # po wycięciu „eee” Whisper skleja „Tak, bo” w „bo”
    ("B3", 1280.54): [dict(word="systemu,", start=1280.64, end=1281.22)],
    ("B3", 1267.02): [dict(word="albo", start=1267.04, end=1267.20), dict(word="system,", start=1267.20, end=1267.54)],   # 13.12: Whisper zaczął „albo” w wyciętym „która” (RMS)
    ("B3", 1277.00): [dict(word="zmienić", start=1277.02, end=1277.76)],
    ("B3", 1279.36): [dict(word="architekturę", start=1279.44, end=1280.08)],
    ("B3", 1273.22): [dict(word="pewnego", start=1273.24, end=1273.70), dict(word="sposobu", start=1273.70, end=1274.20)],
}


def apply_cuts(code, segs):
    """Jak ex.apply_src_cuts, ale słowa ze świeżej transkrypcji mają dobre czasy: słowo w wycięciu wypada,
    nie przechodzi za cięcie."""
    out = []
    for src, s, e, ws in segs:
        parts = [(s, e, list(ws))]
        for spec in ex.SRC_CUTS.get(code, []):
            a, b = spec["cut"]
            nxt = []
            for ps, pe, pw in parts:
                if not (ps < a < pe and ps < b < pe):
                    nxt.append((ps, pe, pw)); continue
                after = AFTER_CUT_WORDS.get((code, b)) or [w for w in pw if w["start"] >= b - 0.03]
                tail = [w for w in pw if w["start"] >= (after[-1]["end"] if (code, b) in AFTER_CUT_WORDS else b - 0.03)]
                if (code, b) in AFTER_CUT_WORDS:
                    after = after + [w for w in tail if w["start"] >= after[-1]["end"] - 0.05]
                nxt += [(ps, a, [w for w in pw if w["end"] <= a + 0.05]), (b, pe, after)]
                print(f"  zająknięcie {code} @{src} {a:.2f}–{b:.2f}: {spec['why']}")
            parts = nxt
        out += [(src, ps, pe, pw) for ps, pe, pw in parts]
    return out


ex.apply_src_cuts = apply_cuts


def scan(code):
    segs = ex.apply_src_cuts(code, segs_for(code))
    for src, s, e, ws in segs:
        print(f"  {src} {s:.2f}–{e:.2f}: {' '.join(w['word'].strip() for w in ws)}")
    ex.stutter_scan(code, segs)


# Napisy po złożeniu: dokładne sekwencje słów (z interpunkcją) → zamiana, ta sama liczba słów
POST_FIX = {
    "S2": [(("widzieć,", "dostajemy"), ("widzieć.", "Dostajemy")), (("widzieć", "Dostajemy"), ("widzieć.", "Dostajemy")),
           (("Zostosowujemy",), ("Dostosowujemy",)), (("zostosowujemy",), ("Dostosowujemy",)), (("dostosowujemy",), ("Dostosowujemy",)),
           (("perspektywy.", "dostajemy"), ("perspektywy.", "Dostajemy")), (("zapisywane", "Tutaj"), ("zapisywane.", "Tutaj"))],
    "S3": [(("chciałbym,",), ("Chciałbym,",)), (("miesięcy,",), ("miesięcy.",)), (("od", "was,"), ("od", "Was,")),
           (("zrealizował.", "zlecam"), ("zrealizował.", "Zlecam")), (("wykonać", "Już"), ("wykonać.", "Już"))],
    "B1": [(("Jeżeli", "np.."), ("Jeżeli", "np.")), (("jeżeli", "np."), ("Jeżeli", "np.")), (("tkaninę,", "Tu"), ("tkaninę,", "tu")), (("no", "to", "powiedzmy,"), ("No", "to", "powiedzmy,")), (("of", "materials"), ("of", "materials."))],
    "B2": [(("że", "System"), ("że", "system")), (("wybrana", "Tutaj"), ("wybrana.", "Tutaj")),
           (("tu", "inny", "klient", "wie", "pozycję"), ("Tu", "inny", "klient,", "dwie", "pozycje")),
           (("oczywiście", "to", "jest"), ("oczywiście", "tutaj to", "jest"))],
    "B3": [(("Raz,,", "dwa,,"), ("Raz,", "dwa,")), (("raz,", "dwa,"), ("Raz,", "dwa,")),
           (("potrzebujesz", "To,,"), ("potrzebujesz.", "To,")), (("potrzebujesz", "to,"), ("potrzebujesz.", "To,")),
           (("rok,", "jest"), ("rok.", "Jest")), (("przed", "Oczywiście"), ("przed.", "I oczywiście")), (("przed.", "Oczywiście"), ("przed.", "I oczywiście")), (("i", "Oczywiście"), ("i", "oczywiście")), (("bazę,", "albo"), ("bazę", "albo"))],
}


POST_FIX["S1"] = POST_FIX["B2"] + [(("i", "Tutaj"), ("i", "tutaj"))]   # B3 10.12: wielka litera po „i” w napisie


def post_fix(path, code):
    ws = json.load(open(path))
    toks = [w["word"] for w in ws]
    for old, new in POST_FIX.get(code, []):
        for i in range(len(toks) - len(old) + 1):
            if tuple(toks[i:i + len(old)]) == old:
                for k, n in enumerate(new):
                    toks[i + k] = n
    for w, t in zip(ws, toks):
        w["word"] = t
    path.write_text(json.dumps(ws, ensure_ascii=False, indent=0))
    print("  napisy:", " ".join(toks))


def main():
    lib = Path(sys.argv[1]).resolve(); mode = sys.argv[2]; codes = sys.argv[3:] or list(CLIPS)
    if mode == "scan":
        for c in codes:
            print(f"== {c}"); scan(c)
        return
    if mode == "export":
        if True:   # 13.12: B1/B3 (partia --anim) — ten sam ogon słowa przy pauzach 1467,97 / 1290,61 co w rolkach S 10.12
            # 10.12 rolki S: przy −33 dB skracanie pauz cięło w ogonie słowa (edge_check: −46…−53 dB za końcem zakresu,
            # S1 693,34 / 729,30, S2 1019,09) — pauzy liczone od −38 dB
            ex.SILENCE_DB = -38
        edl = {c: dict(title=CLIPS[c]["title"]) for c in CLIPS}
        reg = lib / "data" / "external-clips.json"
        entries = {x["id"]: x for x in json.load(open(reg))}
        orig_plan = rp.plan
        for c in codes:
            rp.plan = lambda r, cut, c=c: segs_for(c)
            ex.SOURCE_KEY = SOURCE_KEY
            entry = ex.export(c, lib, edl)
            entry["origin"] = "Youtube Projects/27-11 (odcinek14_rolki.py, odcinek 14 BOM)"
            post_fix(lib / "build" / "library" / entry["id"] / "words.json", c)
            entries[entry["id"]] = entry
            print(f"✓ {entry['id']} {entry['duration']:.1f} s, sklejki {entry['splices']}")
        rp.plan = orig_plan
        reg.write_text(json.dumps([entries[k] for k in sorted(entries)], ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
