"""Plan montażu dokładnego odcinka 14 (faza 2) — dodatki do list cięć z edl_odcinek14.py.

Czasy w sekundach ŹRÓDŁA kamery danego bloku (bom3/bom4). Render przycina okna do zakresów cięć.

  png(name, a, b)          grafika z graphics/<name>.png na wierzchu (wjazd/zjazd 0,25 s)
  split(name, a, b)        układ dzielony: kamera przesunięta w lewo + prawy panel graphics/<name>.png
  broll(screen, t0, a, b)  ekran od t0 (bez synchronizacji) pod narrację czytaną z promptera, kamera w rogu
  camera(a, b)             w bloku z ekranem: na ten czas sama kamera (np. biały ekran ładowania)
  blur(a, b)               ekran rozmyty (terminal z nazwami innych sesji)

Decyzje MK na noc 30.11 (domyślne, do odwrócenia): wersja główna A+B; terminal rozmyty; „kod przygotowany
wcześniej” jako napis; „23 zł” — znacznik w kadrze, bez zgadywania; CTA zostaje „30 minut”.
"""

import edl_odcinek14 as E


def png(name, a, b): return dict(kind="png", name=name, a=a, b=b)
def split(name, a, b): return dict(kind="split", name=name, a=a, b=b)
def broll(screen, t0, a, b, pip=True):
    """Ekran pod mową; pip=False = sam ekran, bez kamery w rogu (MK 10.12: „pokazany ekran sam beze mnie”)."""
    return dict(kind="broll", screen=screen, t0=t0, a=a, b=b, **({} if pip else {"pip": False}))
def camera(a, b): return dict(kind="camera", a=a, b=b)
def cutaway(file, a, b, t0=0.0):
    """Przebitka na cały kadr z biblioteki assets/broll (wideo albo zdjęcie z powolnym najazdem); głos MK leci dalej."""
    return dict(kind="cutaway", file=file, a=a, b=b, t0=t0)
def blur(a, b): return dict(kind="blur", a=a, b=b)
def zoom(a, b, cx, cy, z=2.0): return dict(kind="zoom", a=a, b=b, cx=cx, cy=cy, z=z)   # przybliżenie na element ekranu


def split_steps(name, a, b, item_starts, lead=0.1):
    """Panel z listą odsłaniany punkt po punkcie (MK 09.12, uwaga 457f6f3702): <name>-r<k> = k punktów ostrych,
    reszta rozmyta, do chwili, gdy MK zaczyna mówić o punkcie (start słowa z transkryptu − lead); po ostatnim — pełny."""
    edges = [a] + [max(a, t - lead) for t in item_starts] + [b]
    names = [f"{name}-r{k}" for k in range(len(item_starts))] + [name]
    return [split(n, x, y) for n, x, y in zip(names, edges, edges[1:]) if y - x > 0.04]

CHAPTER_CARD_LEN = 3.5

# Cięcia wewnątrz zakresów — te same, co w rolkach z tego materiału (odcinek14_rolki.SRC_CUTS, granice z RMS).
# Rolka i odcinek z tego samego fragmentu mają być co najmniej tak samo czyste (MK 09.12).
SRC_CUTS = {
    "bom3": [(1327.72, 1328.10),   # B2 D 09.12: „ich … ceny” — pauza skrócona (bez „eee”); druga sklejka 0,3 s obok dawała G (09.12)
             (2014.10, 2014.95),   # „zlecam, eee, mojemu” — dołki −57/−37 dB, „eee” 2014,16–2014,88
             (784.50, 786.45),     # „uczyli, [uczyli, w naszym] nasz system” — powtórka i falstart, dołki −55/−76 dB
             (764.80, 766.47),     # „tkaninę, eee, bo widzimy” — „eee” 765,30–766,11
             (2169.50, 2169.78),   # „jakie, jakiej sumie” → „jakiej sumie”
             (2170.70, 2171.70),   # „sumie, yyy, ile sztuk”
             (2199.10, 2199.70),   # „rolami, yyy, i do danej roli”
             (1330.76, 1331.85),   # B3 09.12: „ma właśnie, eee, swoje ceny” (wypełniacz 1330,80–1331,08)  # 10.12 B3 v3: +„swoje,” (powtórka; sklejka z filtrem wypełniaczy: „ma właśnie swoje ceny”)
             (412.66, 414.80),     # 10.12 MK [2:44] „dziwna przerwa”: 2,7 s ciszy po „w danym produkcie.” → 0,3 s + 0,3 s (oddech 412,75–412,95 wycięty)
             (1528.10, 1528.88),   # 10.12 „procentach, w [sławnych] tym podziale” — powtórzone „sławnych” (dołki −41/−56 dB)
             (1525.70, 1526.40),   # 10.12 B3 v3: „80, eee, sławnych” — garb −20 dB ±1 dB 1525,92–1526,37 (sklejka bez zmiany tekstu)
             (1487.90, 1496.00),   # „siedzisko” całe do 1487,88 (1487,66 ucinało „-ko”); „możemy właśnie wygrać cały półprodukt… możemy wybrać” — pierwsza próba
             (2254.07, 2255.70),   # „to, czego do… czego do wyrobu” — pierwsza próba
             (1255.50, 1257.15),   # B3 09.12: „o wiele szybciej, o wiele szybciej” — pierwsza próba (splice: „przewidzieć o wiele szybciej do tego dojść”)
             (1384.90, 1385.40),   # „ważne, żeby, żeby tutaj” — pierwsze „żeby”
             (2024.82, 2025.90),   # B2 09.12: „tak zwane, mmm, official” — przeciągnięty wypełniacz 2024,92–2025,36
             (2027.80, 2028.70),   # „bill, eee, of materials” — wypełniacz 2027,96–2028,62
             (1362.58, 1363.58),   # B3 09.12: „do, eee, poduszki dekoracyjnej” (wypełniacz 1363,04–1363,48)
             (1380.50, 1381.70),   # „zmieniać, eee, dostosowywać” (1381,04–1381,68)
             (896.86, 897.64),     # „jest na, yyy, szwalnie” (897,00–897,52)
             (944.94, 946.14),     # „półprodukty, to, yyy, do tego” (945,52–946,04)
             (1791.10, 1793.50),   # 10.12 B3 v3: 1790,80 ucinało „-cy” (master: „prac.”; „-cy” 1790,80–1791,05, cisza −53 dB od 1791,08) |
             #                       „ile godzin pracy | będzie nam tym wszystkim, eee, podtrzy…” — przejęzyczenie i porzucone słowo,
                                   #   zdanie kończy się na „ile godzin pracy.” (autokorekta, sens bez zmian)
             # 09.12 skaner garbów stałego poziomu + weryfikacja sklejką (tekst bez zmian = wypełniacz):
             (1519.69, 1520.19),   # „to jest, eee, to samo”
             (716.64, 717.21),     # „wybieramy, eee, tutaj”
             (758.60, 759.08),     # „już na, yyy, ile sztuk”
             (952.50, 953.66),     # „całe, całe tutaj” — pierwsze „całe”  # 10.12 B3 v3: zostawało „cały, cały” — wycięte też pierwsze „cały” (dołki −46/−45 dB)
             (961.43, 961.90),     # „paczki. eee Więc znowu”
             (2179.55, 2180.28),   # „zrobimy. yyy Tutaj to są”
             (821.48, 822.12),     # „Przejdźmy sobie, hmm, tutaj te wszystkie rzeczy” (B2 E)
             (1030.88, 1032.04),   # B3 09.12: „i komentarze” wymówione jak „komentujcie” — blok kończy się na „wcześniej.”
             (1271.88, 1273.16),   # B3: „porobić pewnego… pewnego sposobu” (start w dołku 1273,16, −67 dB; 1273,22 = nagłos)
             (1276.60, 1277.00),   # B3: „przenieść, zzz… zmienić”
             (1277.77, 1279.36),   # B3: „architekturę informacji, architekturę systemu” → „architekturę systemu” (MK 08.12)
             (1280.10, 1280.60),   # B3: „architekturę, przepraszam, systemu”
             (1458.32, 1458.78),   # B1: „kosztowała ponad niecałe” → „kosztowała niecałe” (dołki −50 / −62 dB)
             (1426.25, 1428.60)],  # 09.12: 2,4 s pauzy „podzielić … na różne części” (8:35) → ~0,3 s; ekran stoi (sam kursor)
    "bom4": [],
}
# Przełączniki decyzji MK (premiera.md) — stan domyślny = jak w nagraniu; render v2 09.12 w stanie dzisiejszym:
#   1 wersja A/AB → render_episode.py A | AB          2 zdanie „23 zł” → E.CUT_23 (znacznik roboczy usunięty na stałe)
#   3 napis przy [1:24] → NOTE_OM                      4 „W następnym odcinku…” [21:08] → E.CUT_NEXT
#   10 „18 pozycji” → E.CUT_18
NOTE_OM = False
if E.CUT_NEXT:
    SRC_CUTS["bom3"].append((2257.34, 2263.58))   # dołki −63 / −54 dB; zostaje „…czego do wyrobu nie wpisywać. Jeśli chcesz…”


# 09.12 bramka episode14_gate (B1 na KAŻDYM cięciu): krawędzie przesunięte do dołka obwiedni RMS. Klucz = krawędź
# ze snap() (znacznik Whispera), wartość = krawędź z pomiaru. Bez tego: „człowie…”, „Logi” od połowy, stuki.
EDGE_FIX = {
    ("bom4", 28.5): 28.70,      # start haka: przed „Klient” stuk/oddech 28,50 (90 ms) → start w ciszy przed słowem
    ("bom3", 503.49): 503.66,   # „nie metry.” — ogon do 503,58
    ("bom3", 725.17): 725.26,   # „pokazać.” — ogon do 725,22
    ("bom3", 819.9): 819.80,    # „Przejdźmy” zaczyna się 819,86 — start w dołku 819,80
    ("bom3", 975.91): 976.18,   # „zadziało.” — ogon do 976,0
    ("bom3", 1067.23): 1067.76, # „z wysyłkami, zwrotami.” — koniec był w środku wyliczenia
    ("bom3", 1584.7): 1584.70,
    ("bom3", 1585.0): 1584.70,  # start w środku „Logi” → przed „Logi, czyli coś…”
    ("bom3", 1620.0): 1619.87,  # koniec przed stukiem 1619,92
    ("bom3", 1751.32): 1751.50, # start łapał końcówkę „-nia” (urywek 120 ms) → po niej
    ("bom3", 1764.03): 1764.36, # „człowiekowi” brzmi do 1764,1 (znacznik Whispera 1763,88)
    ("bom3", 1828.41): 1828.62, # „podświetli.” — ogon do 1828,48
    ("bom3", 1308.55): 1308.58, # 06→07 przed łącznikiem: „potrzebne. I teraz” bez ciszy; dołek 1307,8–1308,3 to szczelina
    ("bom3", 1308.63): 1308.60, #   W ŚRODKU „potrzebne” — granica z transkrypcji długiego okna (całe do 1308,56, „I teraz” od 1308,62)
    ("bom3", 1345.47): 1343.10, # 07→08 przed łącznikiem: rozdział zaczyna się od pytania „ale teraz na czym to polega?”
    ("bom3", 1345.53): 1343.10, #   (B3 09.12: 1344,66 ucinało „polega” za łącznikiem); dołek −54 dB po „inna,”
    ("bom3", 1527.11): 1530.68, # 10.12 MK v2j [9:59] „sławnych procent… urywa”: zdanie dokończone „…w tym podziale z Open Mercato.” (dołek −52 dB)
    # (wcześniej 1527.25) „…procentach,” — 1527,11 wchodziło w końcówkę, 1526,90 ucinało „procentach” (szczelina w słowie);
                                #   dołek −45 dB 1527,25, transkrypcja długiego okna: „procentach” całe od 1527,22
    ("bom3", 2048.33): 2047.30, # „co pokazuje, że” urwane → koniec po „na karcie firmy.” (dołek −65 dB)
    ("bom3", 2242.71): 2242.92, # „w innej formie.” — ogon do 2242,8
}


def fix_edge(src, t):
    return EDGE_FIX.get((src, round(t, 2)), t)


def split_cuts(src, s, e):
    """[s, e) minus SRC_CUTS → lista kawałków (zoom-cut na każdym cięciu robi render naprzemiennie)."""
    s, e = fix_edge(src, s), fix_edge(src, e)
    pieces, t = [], s
    for a, b in sorted(SRC_CUTS.get(src, [])):
        if s < a < e:
            pieces.append((t, a)); t = max(t, b)
    pieces.append((t, e))
    return [(x, y) for x, y in pieces if y - x > 0.05]

EXTRAS = {
    "01-hak": [png("card-question", 58.95, 62.95),      # z rolki B2 (kinetic): „Ile metrów tkaniny / na to zamówienie?”
               # 10.12 MK v2j [1:12] i [1:20]: przebitki z biblioteki — hala szwalni pod „musisz zadzwonić na halę”,
               # zeszyt (pismo nieczytelne) pod „siedziała w zeszycie jednej osoby”
               cutaway("stills/s08-szwalnia-meble-ogrodowe.jpg", 63.30, 66.40),
               cutaway("video/s05-zeszyt-na-hali.mp4", 72.50, 75.90),
               png("lower-case-study", 75.9, 82.6)],
    # punkty: „Zamówienie” 103,2 · „Ktoś siada i przepisuje” 106,3 · „potem liczy na kartce” 114,6 · „dopóki ta jedna osoba” 119,4
    "02-problem": split_steps("panel-problem", 103.0, 124.45, [103.2, 106.3, 114.6, 119.4]),
    "04-koncepcja": [
        # mowa: półprodukty 397,1 · produkty końcowe 399,4 · zestawy 404,5 (panel w tej kolejności — build_graphics REVEAL)
        # 10.12 MK v2j [2:44] „dziwna przerwa… mówię, że zapraszam na ekran, a ekranu nie ma… ekran sam beze mnie”:
        # panel z trzema poziomami (pasek boczny) do pełnego odsłonięcia, potem SAM ekran Wyrobów (BOM), bez kamery w rogu
        *split_steps("panel-levels", 394.5, 406.0, [397.1, 399.4, 404.5]),
        broll("E2", 680.0, 406.0, 427.1, pip=False),   # wyroby: zakładki zestawy / półprodukty / produkty końcowe
        broll("E2", 450.0, 427.1, 440.25),     # materiały: lista
        broll("E2", 648.0, 440.25, 445.5),     # tkaniny: grupy
        split("panel-fabric", 445.5, 461.5),
        # marker-23 („DO SPRAWDZENIA”) usunięty na stałe 09.12: znacznik roboczy nie może być w żadnym renderze;
        # samo zdanie o 23 zł zostaje do decyzji MK 2 (edl.CUT_23)
        broll("E2", 712.0, 470.2, 480.3),      # z rolki B1: ekran poduszki pod „Popatrz na jedną poduszkę…” (E2 11:52)
        *split_steps("panel-catalog-order", 480.2, 488.5, [481.5, 484.0, 486.8]),   # katalog · a zamówienie · jak to wymieszasz
        split("panel-100-kopii", 488.5, 494.1),   # z rolki B1 (pile_grid): 100 kopii tej samej poduszki, różnią się kolorem
        split("panel-zip", 495.0, 503.6),
    ],
    "05-materialy": [],
    "06-pola-na-start": [png("card-fields", 1251.5, 1257.0),
                         png("card-three-six", 1249.0, 1251.4),       # z rolki B3 (kinetic): „Na początku trzy? Rozbudujesz do sześciu.”
                         png("card-key", 1282.0, 1285.6),             # z rolki B3 (beat): „Kluczowe”
                         png("card-limit", 1291.6, 1297.1)],          # z rolki B3 (beat): „Ale znajdź granicę”
    "07-tkaniny": [],
    "08-wyrob-i-kalkulator": [png("card-calc", 1465.3, 1471.0)],
    "09-produkt-koncowy": [],
    "10-import": [camera(726.8, 734.8), png("card-match", 741.5, 746.5)],
    "11-brak-dopasowania": [png("card-no-match", 1757.0, 1762.0),
                            png("card-no-guess", 1762.0, 1764.4)],   # z rolki B2 (kinetic): „Decyzja zostaje u człowieka”
    "12-zapotrzebowanie": [],
    "13-zamowienie-karta-etykiety": [png("card-labels", 939.6, 945.0)],
    "14-om-w-pudelku": [],
    "15-logi": [png("card-logs", 1584.2, 1588.2)],
    "16-zakladka-intro": [png("card-ciekawa", 1923.9, 1927.4)],
    "17-zakladka-agent": [blur(1966.0, 2049.0), png("terminal", 1970.4, 1980.0), png("term-ask", 1980.3, 1989.4), png("term-data", 1998.3, 2004.6),
                          png("term-voice", 2011.3, 2016.4), png("term-work", 2022.0, 2031.0),
                          # 10.12 MK v2j [19:07] [19:48]: „Kod zakładki był przygotowany wcześniej” i „Zakładka przygotowana przed
                          # nagraniem” usunięte; [20:00] w miejscu skoku w nagraniu (2105,7 → 2158,4) plansza „10 minut później”
                          png("card-later", 2158.44, 2161.6), png("card-tab-result", 2164.5, 2170.0)],
    "18-granice": split_steps("panel-limits", 2217.2, 2242.8, [2219.5, 2224.6, 2229.5]),   # norma · zapotrzebowanie · pięć wyrobów
}

# CTA kończy się przed „Dziękuję i do zobaczenia” — pożegnanie idzie po planszy „Subskrybuj”
CTA_END = 2272.40
BYE = ("bom3", 2272.40, 2274.30)

# Zaproszenie na konsultację (ins-mid) po najmocniejszym konkrecie — karta produkcyjna i etykiety
MID_AFTER = "13-zamowienie-karta-etykiety"

# Cold open od nowa (MK 09.12): wariant z episode14_hook.VARIANTS — granice w ciszy, każde zdanie domknięte.
# None = stary teaser (urwany: „-mu” na starcie, „do…” i „człowie…” na końcach) — do renderu wybrać v1/v2/v3.
HOOK = "v1"   # 09.12: v1 do renderu v2 (pytanie → zeszyt → 16 na 16); alternatywy v2/v3 w podglądzie

# „W tym odcinku”: problem → ból → liczba → wynik (src, od, do, ekran)
TEASERS = [
    ("bom4", 58.5, 62.0, None),                    # „Ile metrów tkaniny potrzebujesz na to zamówienie?”
    ("bom4", 69.2, 75.9, None),                    # „…cała wiedza… siedziała w zeszycie jednej osoby.”
    ("bom3", 741.6, 746.05, ("E2", None)),         # „16 na 16 rozpoznał, znalazł 100% dopasowania”
    ("bom3", 1757.0, 1764.0, ("E2", 1151.0 + (1757.0 - 1751.3))),  # „System nie zgaduje na siłę…”
]


# 09.12 (MK: „brakuje mi trochę przybliżeń, jak pokazuję coś w systemie”): przybliżenie na element, o którym mówię.
# (czas słowa w źródle, cx, cy w warstwie ekranu 1728×1080, z, element) — współrzędne z klatek z siatką 216 px
# (out/zoom-candidates.json → scratchpad zc/sheet*.jpg). Wjazd 0,4 s, trzymanie, wyjazd 0,4 s.
ZOOM_POINTS = {
    "05-materialy": [(1155.08, 480, 380, 2.0, "panel filtrów"), (1189.16, 1280, 360, 2.2, "przycisk Perspektywy"),
                     (1206.14, 1280, 420, 2.2, "menu eksportu CSV/JSON/XML")],
    "06-pola-na-start": [(1243.06, 800, 440, 1.8, "pola karty materiału")],
    "07-tkaniny": [(1328.22, 1120, 500, 2.0, "kolumna Cena za metr")],
    "08-wyrob-i-kalkulator": [(1378.34, 660, 500, 1.8, "lista materiałów do BOM"), (1414.36, 1240, 560, 2.0, "przycisk Podziel"),
                              (1447.94, 760, 660, 1.8, "ile sztuk 200 → zapotrzebowanie")],
    "10-import": [(687.56, 1240, 500, 2.0, "przycisk Importuj plik"), (726.94, 1000, 720, 2.0, "przycisk Importuj i dopasuj"),
                  (741.62, 580, 345, 2.0, "16 na 16 rozpoznanych"), (759.26, 880, 560, 1.8, "zużycie materiału w produkcji")],
    "11-brak-dopasowania": [(1754.3, 1120, 600, 1.7, "pozycje na czerwono — brak dopasowania")],
    "12b-cena-z-cennika": [(1822.42, 660, 500, 2.0, "cena z zamówienia vs cennik")],
    "13-zamowienie-karta-etykiety": [(915.56, 600, 460, 2.0, "etykiety z kodami")],
    "14-om-w-pudelku": [(1046.54, 1360, 280, 2.3, "ikonka zegarka — historia")],
    "15-logi": [(1589.42, 800, 480, 1.8, "wpis w logu audytu")],
    "17-zakladka-agent": [],   # terminal rozmyty 1966–2049 — przybliżenie na rozmycie nic nie pokazuje (09.12)
}
if NOTE_OM:   # decyzja 3: napis od „cały przepływ” do końca zdania (bom4 77,5–82,9)
    EXTRAS["01-hak"] = list(EXTRAS.get("01-hak", [])) + [png("card-om-note", 77.5, 82.9)]
# 09.12 rytm (qa_review L): dziury > 30 s bez zmiany formy wypełnione przybliżeniami na to, o czym MK mówi
RHYTHM_ZOOMS = {'05-materialy': [(1171.42, 580, 560, 1.8, 'gąbki po filtrze typu')], '08-wyrob-i-kalkulator': [(1347.56, 472, 214, 2.2, 'zakładki półprodukty / produkty końcowe'), (1355.0, 930, 520, 1.8, 'kolumna Poziom'), (1396.0, 600, 500, 1.8, 'lista materiałów poduszki')], '09-produkt-koncowy': [(1497.6, 540, 540, 2.0, 'półprodukty w BOM kompletu'), (1507.6, 500, 400, 1.8, 'struktura wyrobu — wszystkie poziomy')], '10-import': [(701.78, 972, 700, 1.8, 'przykładowe pliki zamówień')], '10b-potega': [(778.4, 1000, 344, 2.0, 'dopasowanie 100%'), (792.9, 560, 560, 1.8, 'co zużyje 120 sztuk'), (807.2, 1280, 216, 2.2, 'przycisk Utwórz zamówienie')], '10c-import-podsumowanie': [(820.9, 1272, 500, 1.8, 'kolumna Tkanina')], '13-zamowienie-karta-etykiety': [(861.64, 420, 290, 2.0, 'karta produkcyjna — nagłówek'), (900.0, 1050, 600, 1.8, 'gąbki i wypełnienia'), (949.48, 800, 500, 2.0, 'etykiety z kodami kreskowymi'), (967.22, 1220, 400, 1.8, 'okno drukowania')], '14-om-w-pudelku': [(1003.5, 760, 560, 1.7, 'pozycje zamówienia'), (1020.34, 720, 488, 2.2, 'zakładki Zwroty / Historia')], '15-logi': [(1609.48, 1200, 600, 1.8, 'czas i status w logu')], '17-zakladka-agent': [(2075.12, 520, 520, 1.8, 'lista firm — Gartenhaus'), (2093.72, 800, 600, 1.8, 'zamówienia klienta'), (2176.24, 700, 520, 1.8, 'zakładka Zamówienia i produkty'), (2192.0, 800, 760, 1.8, 'produkty i tkaniny klienta')]}
for _bid, _pts in RHYTHM_ZOOMS.items():
    ZOOM_POINTS[_bid] = sorted(ZOOM_POINTS.get(_bid, []) + _pts)
for _bid, _pts in ZOOM_POINTS.items():
    EXTRAS.setdefault(_bid, [])
    EXTRAS[_bid] = list(EXTRAS[_bid]) + [zoom(t - 0.1, t + 3.5, cx, cy, z) for t, cx, cy, z, _ in _pts]

CHAPTERS = {  # tytuł rozdziału w opisie YouTube (pierwszy blok rozdziału)
    "01-hak": "Zamówienie po niemiecku" + ("" if E.CUT_18 else ", 18 pozycji"),
    "03-przejscie": "Trzy poziomy wyrobów i tkanina poza BOM-em",
    "05-materialy": "Materiały: filtry, perspektywy, eksport",
    "06-pola-na-start": "Ile pól na start?",
    "07-tkaniny": "Tkaniny i ceny za metr",
    "08-wyrob-i-kalkulator": "Poduszka: BOM i kalkulator na 200 sztuk",
    "09-produkt-koncowy": "Produkt końcowy z półproduktów",
    "10-import": "Import Excela klienta: 16 na 16",
    "11-brak-dopasowania": "Brak dopasowania i zapotrzebowanie",
    "13-zamowienie-karta-etykiety": "Zamówienie, karta produkcyjna, etykiety",
    "14-om-w-pudelku": "Co daje Open Mercato od ręki",
    "15-logi": "Logi audytu",
    "16-zakladka-intro": "Agent dodaje zakładkę w karcie klienta",
    "18-granice": "Granice: kiedy Excel wystarczy",
    "19-cta": "Co dalej",
}
