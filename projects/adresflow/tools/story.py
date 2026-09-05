#!/usr/bin/env python3
"""Spot narracyjny AdresFlow ~20 s — obraz i napisy sterowane lektorem.

Problem, który to rozwiązuje: przy jednym pliku lektora napisy miały timing
procentowy i nie trafiały w słowa. Tutaj lektor jest pocięty na frazy, każda
mierzona osobno — a napisy i cięcia montażowe wynikają z JEJ długości.
Kolejność jest odwrotna niż zwykle: najpierw głos, potem obraz pod głos.
"""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
# assets/ = materiał nieodtwarzalny (kupiony za kredyty albo dostarczony),
# build/  = wszystko, co skrypty potrafią wytworzyć od nowa (poza gitem).
SHOTS_DIR = os.path.join(ROOT, "assets", "shots")
VOICE     = os.path.join(ROOT, "assets", "voice")
MUSIC     = os.path.join(ROOT, "assets", "music", "music.mp3")
BUILD     = os.path.join(ROOT, "build")
SCREENS   = os.path.join(BUILD, "screens")
OV        = os.path.join(BUILD, "overlays")
TMP       = os.path.join(BUILD, "cache")
for d in (BUILD, OV, TMP):
    os.makedirs(d, exist_ok=True)


def shot_path(name):
    """Ujęcia źródłowe leżą w assets/shots/, ekrany renderowane z HTML w build/screens/."""
    for base in (SHOTS_DIR, SCREENS):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return p
    raise SystemExit(
        f"Brak ujęcia '{name}'. Szukałem w assets/shots/ i build/screens/.\n"
        f"Ekrany produktu renderuje: cd ../screens && ./render.sh")

sys.path.insert(0, HERE)
import brand  # noqa: E402  (paleta, fonty, komponenty plansz)

W, H = 1080, 1920
MAX_SLOW = 1.15   # powyżej tego spowolnienie widać jako slow motion i gasi hook
# Lustrzany limit dla drugiej strony. Przez długi czas go NIE BYŁO i to jest
# pułapka: `MAX_SLOW` pilnował tylko spowolnienia, więc ujęcie dłuższe od swojej
# frazy było przyspieszane bez żadnej granicy. Przy staccato („Wycena." — 0,93 s)
# celującym w 14-sekundowy ekran produktu wychodziło x15 i obraz migał.
# Powyżej tego progu NIE przyspieszamy, tylko TNIEMY — tak jak zrobiłby montażysta.
MAX_FAST = 1.60
ZOOM = 1.30       # zbliżenie w drugiej części ujęcia (zamiast spowalniania)
TAIL = 3.20       # endcard po ostatniej frazie
AI_MARK_IN  = 0.35  # oznaczenie treści AI — wchodzi od razu…
AI_MARK_OUT = 4.20  # …i znika, żeby nie siedzieć w kadrze przez cały spot
MUS_VOL = 0.40    # poziom podkładu przed duckingiem
MUS_THRESH = 0.12 # próg duckingu — niżej = agresywniej ścisza pod lektorem
MUS_RATIO = 4     # stopień ścisznięcia (8 brzmiało jak wyciszenie)

# Ujęcia, w których postać MÓWI — ich obraz jest zsynchronizowany z audio,
# więc nie wolno ich rozciągać ani przyspieszać (rozjechałby się lip-sync).
# Zamiast tego wycinamy z oryginału fragment odpowiadający czasowi w timeline.
SYNC_SHOTS = {"agentka"}

# Ujęcia, których treść NARASTA od pierwszej klatki. Gdy trzeba je skrócić,
# bierzemy POCZĄTEK, nie koniec.
#
# Domyślnie cięcie idzie od końca, bo tam siedzi wynik: dojechana transformacja
# przed/po, gotowy ekran produktu, domknięty gest aktora. Ale rozmowa na
# telefonie tak nie działa — wycinek z końca startuje w środku wymiany zdań
# i widz widzi odpowiedź na pytanie, którego nie było. Dokładnie to zepsuło
# spot 19: czat zaczynał się od 0,84 s i „Odpowiadasz…" wisiało bez pytania.
HEAD_SHOTS = {"ekran-wa", "ekran-wa-notif", "ekran-wa-blur", "ekran-of"}


def music_offset(path, need):
    """Najgłośniejszy fragment utworu o długości `need`.

    Podkłady z bibliotek zwykle mają CICHE INTRO — start od 0 s daje efekt
    „muzyki nie słychać, dopiero potem się rozkręca". Mierzone: Magic Marker
    i Monks są na starcie o 5,4 dB cichsze niż w środku.
    """
    total = dur(path)
    if total <= need + 1:
        return 0.0
    best, best_rms = 0.0, -999.0
    step = max(5.0, (total - need) / 8)
    ss = 0.0
    while ss + need <= total:
        out = subprocess.run(
            ["ffmpeg", "-v", "info", "-ss", f"{ss}", "-t", "8", "-i", path,
             "-af", "astats=metadata=1:reset=0", "-f", "null", "-"],
            capture_output=True, text=True).stderr
        vals = [float(m) for m in re.findall(r"RMS level dB:\s*(-?\d+\.?\d*)", out)]
        if vals:
            r = sum(vals) / len(vals)
            if r > best_rms:
                best_rms, best = r, ss
        ss += step
    return best
SIL_DB = "-32dB"  # próg ciszy przy wykrywaniu granic fraz
SIL_MIN = 0.22    # minimalna pauza uznawana za granicę frazy


def _silence_bounds(path, db, d):
    out = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", path,
         "-af", f"silencedetect=noise={db}:d={d}", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    starts, ends = [], []
    for line in out.splitlines():
        if "silence_start:" in line:
            starts.append(float(line.split("silence_start:")[1].strip()))
        elif "silence_end:" in line:
            ends.append(float(line.split("silence_end:")[1].split("|")[0].strip()))
    total = dur(path)
    bounds, prev = [], 0.0
    for s, e in zip(starts, ends):
        if s > prev + 0.25:          # pomiń mikroprzerwy wewnątrz słowa
            bounds.append((prev, s))
            prev = e
    bounds.append((prev, total))
    # Gdy nagranie KOŃCZY SIĘ ciszą, ostatnia domknięta granica ma zerową
    # długość i `detect_phrases` melduje o jedną frazę za dużo — scenariusz
    # zgodny z tekstem wygląda wtedy na rozjechany. Odrzucamy taki ogon,
    # bo nie ma w nim ani słowa; 0,05 s to próg poniżej jednej klatki przy 30 fps.
    if len(bounds) > 1 and bounds[-1][1] - bounds[-1][0] < 0.05:
        bounds.pop()
    return bounds


def detect_phrases(path, want=None):
    """Granice fraz z JEDNEGO pliku lektora (silencedetect).

    Kluczowe dla spójności głosu: generowanie każdej frazy osobno daje
    niezależny sampling — barwa i akcent potrafią się zmienić w połowie
    spotu (słychać dwie różne osoby, nazwa marki raz po polsku, raz po
    angielsku). Jeden plik + cięcie po ciszy rozwiązuje to definitywnie.

    Nagrania różnią się dynamiką, więc jeden sztywny próg nie działa dla
    wszystkich — gdy znamy oczekiwaną liczbę fraz, dobieramy próg
    automatycznie zamiast strojenia ręcznego przy każdym nowym lektorze.
    """
    grid = [(SIL_DB, SIL_MIN), ("-35dB", 0.20), ("-38dB", 0.18), ("-30dB", 0.16),
            ("-42dB", 0.15), ("-30dB", 0.12), ("-45dB", 0.15), ("-28dB", 0.10)]
    best = None
    for db, d in grid:
        b = _silence_bounds(path, db, d)
        if want is None:
            return b
        if len(b) == want:
            return b
        if best is None or abs(len(b) - want) < abs(len(best) - want):
            best = b
    return best

# Napis + ujęcie dla KOLEJNYCH fraz wykrytych w vo-full.mp3.
# Liczba wpisów musi zgadzać się z liczbą fraz (skrypt to weryfikuje).
# Retoryka: kontrast z ceną u grafika, ale o naszej cenie nie mówimy —
# zamiast kwoty prowadzimy do darmowych kredytów startowych.
# Teksty lektora — JEDEN plik audio na spot, generowany z tego stringa.
#
# Trzymamy je tutaj, bo przy zmianie „30 → 15 kredytów" okazało się, że nigdzie
# ich nie było i trzeba było odtwarzać nagrania Whisperem. Liczby i skróty pisz
# fonetycznie („trzy de", „piętnaście"), inaczej lektor je przekręca.
#
# Regeneracja: tools/voice.py <klucz>. Po każdej zmianie sprawdź, czy liczba
# fraz wykrytych w audio zgadza się ze scenariuszem — skrypt to weryfikuje.
VO_TEXT = {
    "story": "Znowu dostajesz rzut na kartce? U grafika zapłacisz osiemset "
             "dziewięćdziesiąt dziewięć złotych i poczekasz tydzień. Tutaj wrzucasz "
             "zdjęcie kartki. I masz gotowy render trzy de w sześćdziesiąt sekund. "
             "Pokaż klientowi, jak naprawdę wygląda mieszkanie. Wejdź na Adres Flow "
             "i odbierz piętnaście darmowych kredytów.",
    "hs":    "Mieszkanie do sprzedaży wygląda jak sprzed dekady. Sprzątanie. "
             "Wynoszenie rzeczy. Cały dzień pracy, a zdjęcia i tak wychodzą słabo. "
             "Albo jedno zdjęcie i home staging w sztucznej inteligencji. "
             "Wejdź na Adres Flow i odbierz piętnaście darmowych kredytów.",
    "dz":    "Sprzedajesz działkę. Klient patrzy na trawę i nie widzi swojego domu. "
             "Zamiast czekać na projekt i budowę, pokaż mu wizualizację zabudowy "
             "w minutę. Wejdź na Adres Flow i odbierz piętnaście darmowych kredytów.",
    # UWAGA: „ugc" NIE MA lektora w zwykłym sensie. Ścieżka dźwiękowa to własny,
    # zdubbingowany głos agentki wycięty z `raw-ugc-agentka.mp4` — dlatego
    # vo-ugc.mp3 ma dokładnie tyle samo co ujęcie (27,12 s). Wygenerowanie tu
    # lektora rozwala synchronizację ust i wkłada męski głos pod kobietę
    # na ekranie. Odtworzenie:
    #   ffmpeg -i assets/shots/raw-ugc-agentka.mp4 -vn -c:a libmp3lame -q:a 2 \
    #          assets/voice/vo-ugc.mp3
    # Zmiana treści tego spotu wymaga PONOWNEGO DUBBINGU ujęcia, nie nowego TTS.
    "ugc":   None,
    "full":  "Jesteś agentem nieruchomości. Jeździsz, fotografujesz, sprzątasz. "
             "Potem walczysz z programem graficznym. Adres Flow robi to za ciebie. "
             "Home staging ze zwykłego zdjęcia. Rzut trzy de z odręcznej kartki. "
             "Wizualizacja zabudowy działki. Wszystko w minutę, w jednym miejscu. "
             "Wejdź na Adres Flow i odbierz piętnaście darmowych kredytów.",
    "kw":    "Znowu przepisujesz numer księgi wieczystej? Portal, captcha, cztery "
             "działy. Jedno wklejenie. Zamiast dziesięciu kliknięć. Powierzchnia, "
             "właściciel, hipoteka. Wszystko na jednym ekranie. Wejdź na Adres Flow. "
             "Piętnaście kredytów za darmo.",
    "wycena": "Klient pyta, ile warte jest jego mieszkanie. Zgadujesz albo dzwonisz "
              "po kolegach. Wpisujesz adres. Ceny z aktów notarialnych. Nie z ogłoszeń. "
              "Mediana, rozkład, transakcje z okolicy. Za zero kredytów. Odbierz "
              "piętnaście kredytów na start.",
    "oferta": "Oferta w Wordzie, zdjęcia osobno. Opis pisany od zera. Godzina roboty "
              "na jedno mieszkanie. Cztery kroki. Adres, dane, zdjęcia, opis. Gotowe "
              "ogłoszenie do wysłania. Wejdź na Adres Flow. Piętnaście kredytów za darmo.",
    # ── Kampania „całe Studio AI", nie sam rzut 3D (2026-09-01) ───────────
    # Wspólny mianownik: dowodem jest TRANSFORMACJA ZDJĘCIA, a nie opis funkcji.
    # Zdania są krótkie i kropkowane, bo lektor pauzuje na kropce pewniej niż
    # na przecinku — przecinek potrafi się nie rozdzielić i rozjeżdża napisy.
    # Copy przepisane pod materiał v2 (2026-09-05). Stara wersja mówiła
    # „zmieniło się TYLKO światło i porządek" — na starych zdjęciach to była
    # prawda co do przecinka, na nowych już nie: gdzieniegdzie znika komoda
    # albo zmienia się kolor tapicerki. „Zniknął bałagan i przyszło światło"
    # opisuje to, co widać, i nie obiecuje więcej.
    "meble":  "Nie dodaliśmy ani jednego mebla. Ta sama kanapa. Ten sam stół. "
              "Ta sama kuchnia. Zniknął bałagan i przyszło światło. Nie chodzi "
              "o to, żeby stworzyć inne mieszkanie. Tylko o to, żeby pokazać je "
              "z najlepszej strony. Wgrywasz zdjęcia. Dostajesz je gotowe do "
              "ogłoszenia. Nie okłamujesz. Pokazujesz lepiej. Wejdź na Adres Flow. "
              "Piętnaście kredytów za darmo.",
    "skrzynka": "Słuchaj, agencie nieruchomości. Nie przewijaj. Pokażę ci coś, czego nie zrobi twój "
                "ce er em. Zwykłe zdjęcie mieszkania. Kartka z odręcznym rzutem. "
                "Pusty pokój bez mebli. Działka, na której klient widzi samą trawę. "
                "To nie jest kolejny system do ofert. To skrzynka z narzędziami dla "
                "agenta. Wejdź na Adres Flow. Piętnaście kredytów za darmo.",
    "zakladki": "Słuchaj, agencie nieruchomości. Ile masz teraz otwartych zakładek? Wycena. Mapa. "
                "Księga wieczysta. Zdjęcia. Grafika. A gdyby to wszystko było "
                "w jednym miejscu? Home staging ze zwykłego zdjęcia. Rzut trzy de "
                "z kartki. Zabudowa działki. Po co ci dziesięć narzędzi, skoro "
                "możesz mieć jedno? Wejdź na Adres Flow. Piętnaście kredytów za darmo.",
    # Hook messengerowy: spot otwiera się CUDZĄ rozmową, nie produktem.
    # Ruch w klatce zerowej robią kropki „pisze…", treść — termin, który boli.
    "czekanie": "Klient pyta o ogłoszenie. Odpowiadasz: potrzebuję dwóch albo "
                "trzech dni. A on woli popytać gdzie indziej. Każdy agent to "
                "przeżywa. Czekanie na zdjęcia. Na opis. Na grafikę. Wgraj zdjęcia "
                "do Adres Flow. Home staging w minutę. Rzut trzy de z kartki. "
                "Gotowe zanim odpiszesz na wiadomość. Wejdź na Adres Flow. "
                "Piętnaście kredytów za darmo.",
    # ── Warianty B: ten sam korpus, inny HOOK (2026-09-03) ───────────────
    # Do testu A/B. Zmienia się wyłącznie pierwsze zdanie albo dwa — korpus,
    # ujęcia, plansza końcowa i CTA są identyczne z wariantem A, więc różnica
    # w wynikach da się przypisać hookowi, a nie czemuś innemu.
    #
    # Kierunek wzięty ze zmierzonych otwarć (`.ai/memory/copy-i-hook.md`):
    # ból odbiorcy bije opis produktu, a pytanie bije stwierdzenie. Warianty A
    # otwierały się zapowiedzią („Nie dodaliśmy ani jednego mebla."), B otwierają
    # się stratą, którą agent już poniósł.
    "meble-b": "Dlaczego po tym ogłoszeniu nikt nie dzwoni? Nie dodaliśmy ani "
               "jednego mebla. Ta sama sofa. Ten sam stół. Ta sama szafka. "
               "Zmieniło się tylko światło i porządek. Nie chodzi o to, żeby "
               "stworzyć inne mieszkanie. Tylko o to, żeby pokazać je z najlepszej "
               "strony. Wgrywasz zdjęcia. Dostajesz je gotowe do ogłoszenia. "
               "Nie okłamujesz. Pokazujesz lepiej. Wejdź na Adres Flow. "
               "Piętnaście kredytów za darmo.",
    "skrzynka-b": "Ile ofert straciłeś przez czekanie na grafika? Nie przewijaj. "
                  "Pokażę ci coś, czego nie zrobi twój ce er em. Zwykłe zdjęcie "
                  "mieszkania. Kartka z odręcznym rzutem. Pusty pokój bez mebli. "
                  "Działka, na której klient widzi samą trawę. To nie jest kolejny "
                  "system do ofert. To skrzynka z narzędziami dla agenta. Wejdź na "
                  "Adres Flow. Piętnaście kredytów za darmo.",
    "zakladki-b": "Ile czasu zeszło ci dziś na przeklikiwaniu? Wycena. Mapa. "
                  "Księga wieczysta. Zdjęcia. Grafika. A gdyby to wszystko było "
                  "w jednym miejscu? Home staging ze zwykłego zdjęcia. Rzut trzy de "
                  "z kartki. Zabudowa działki. Po co ci dziesięć narzędzi, skoro "
                  "możesz mieć jedno? Wejdź na Adres Flow. Piętnaście kredytów za darmo.",
    "potencjal-b": "Klient obejrzał działkę i nie oddzwonił. Bo widział samą trawę. "
                   "Pokaż mu granice. A potem pokaż, co może na niej powstać. Dom. "
                   "Podjazd. Ogród. To wciąż ta sama działka. Tylko widać na niej "
                   "przyszłość. Nie sprzedawaj metrów kwadratowych. Sprzedawaj "
                   "możliwości. Wejdź na Adres Flow. Piętnaście kredytów za darmo.",
    "czekanie-b": "Twój klient właśnie pisze do konkurencji. Bo czeka na twoje "
                  "zdjęcia. A ty potrzebujesz dwóch albo trzech dni. Każdy agent "
                  "to przeżywa. Czekanie na zdjęcia. Na opis. Na grafikę. Wgraj "
                  "zdjęcia do Adres Flow. Home staging w minutę. Rzut trzy de "
                  "z kartki. Gotowe zanim odpiszesz na wiadomość. Wejdź na Adres "
                  "Flow. Piętnaście kredytów za darmo.",
    # Nowy kąt: nie „mamy funkcje", ale „odłóż programy graficznę".
    # Bohaterem jest Zaznacz działkę — narzędzie ZA DARMO, którego efekt każdy
    # agent robił kiedyś ręcznie w edytorze grafiki.
    "powiadomienie": "Słuchaj, agencie nieruchomości. Zobacz tę wiadomość. "
                     "Klient pyta o ogłoszenie. Odpowiadasz: potrzebuję dwóch albo "
                     "trzech dni. A on woli popytać gdzie indziej. Każdy agent to "
                     "przeżywa. Czekanie na zdjęcia. Na opis. Na grafikę. Wgraj "
                     "zdjęcia do Adres Flow. Home staging w minutę. Rzut trzy de "
                     "z kartki. Gotowe zanim odpiszesz na wiadomość. Wejdź na "
                     "Adres Flow. Piętnaście kredytów za darmo.",
    # Dwa filmy zbudowane na materiale v2 (2026-09-05).
    # „znikanie" gra tym, że pusty pokój i home staging to TEN SAM kadr —
    # trzy stany jednego zdjęcia, więc przejście jest prawdziwe, a nie
    # zestawione z dwóch różnych mieszkań.
    "znikanie": "Patrz, co dzieje się z tym pokojem. Meble znikają jedne po "
                "drugich. Zostają same ściany. A teraz uwaga. Wracają. Tylko "
                "zupełnie inne. To samo zdjęcie i dwa narzędzia. Pusty pokój "
                "pokazuje metraż. Home staging pokazuje potencjał. Wejdź na "
                "Adres Flow. Piętnaście kredytów za darmo.",
    "rozdzka": "Dotknij zdjęcia. I to wszystko. Bałagan znika. Światło się "
               "poprawia. Mieszkanie wygląda tak, jak powinno. Bez fotografa. "
               "Bez grafika. Bez czekania trzech dni. Wejdź na Adres Flow. "
               "Piętnaście kredytów za darmo.",
    "canva": "Obrys działki na zdjęciu. Tabliczka z adresem i ceną. Kiedyś "
             "robiłeś to w programie graficznym. Kilka godzin, żeby wyglądało "
             "znośnie. I trzeba było być grafikiem. Teraz trzy kliknięcia. "
             "To samo z home stagingiem. Z rzutem trzy de. Z zabudową działki. "
             "Jedno miejsce zamiast pięciu programów. Wejdź na Adres Flow. "
             "Piętnaście kredytów za darmo.",
    "potencjal": "Widzisz tylko działkę? Twój klient też. Pokaż mu granice. "
                 "A potem pokaż, co może na niej powstać. Dom. Podjazd. Ogród. "
                 "To wciąż ta sama działka. Tylko widać na niej przyszłość. "
                 "Nie sprzedawaj metrów kwadratowych. Sprzedawaj możliwości. "
                 "Wejdź na Adres Flow. Piętnaście kredytów za darmo.",
}

SHOTS = {
    "agent":      "raw-agent.mp4",       # klient podaje odręczny szkic
    "grafik":     "raw-grafik.mp4",      # stara metoda: grafik nocą w CAD
    "morph":      "raw-v3-2k.mp4",       # kartka → render 3D (2K)
    "mieszkanie": "raw-mieszkanie.mp4",  # klienci oglądają mieszkanie
    "tablet":     "raw-tablet.mp4",      # render na tablecie
    "ekipa":      "raw-sprzatanie.mp4",  # agent sprząta i porządkuje (NIE remont —
                                         # agenci rzadko remontują, raczej odświeżają)
    "budowa":     "raw-budowa.mp4",      # stara metoda: koparka na działce
    "hs":         "raw-hs-morph.mp4",    # pokój przed → po (home staging)
    "dzialka":    "raw-dz-morph.mp4",    # działka → dom (zabudowa)
    "spacer":     "raw-dzialka-spacer.mp4",  # klienci oglądają dom Z ZEWNĄTRZ
    "agentka":    "raw-ugc-agentka.mp4",  # gadająca głowa (EN → dubbing PL)
    # Ból proceduralny — funkcje ekranowe (KW, wycena, oferta) nie mają
    # widowiskowego „przed/po", więc bohaterem ujęcia jest stara metoda.
    "portal":     "raw-kw-portal.mp4",       # agent nocą przy portalu, stos wydruków
    "niewiem":    "raw-agent-nie-wiem.mp4",  # agent rozkłada ręce przy klientach
    "wydruki":    "raw-biurko-wydruki.mp4",  # biurko zawalone ofertami
    # Ekrany produktu renderowane z HTML przez HyperFrames (../screens/).
    # NIE generujemy ich modelem wideo — UI wychodzi wtedy nieczytelną papką,
    # a polskie napisy bełkotem. Zmiana danych na ekranie = edycja HTML, 0 kredytów.
    "ekran-kw":   "screen-kw.mp4",
    "ekran-wyc":  "screen-wycena.mp4",
    "ekran-of":   "screen-oferta.mp4",
    "ekran-wa":      "screen-wa-oferta-chat.mp4",  # hook: rozmowa bez planszy
    "ekran-wa-blur": "screen-wa-oferta-blur.mp4",  # ta sama rozmowa rozmyta
    # Powiadomienie na wygaszonym ekranie, po nim otwiera się ta sama rozmowa.
    "ekran-wa-notif": "screen-wa-notif-chat.mp4",

    # ── Transformacje przed/po ────────────────────────────────────────────
    # Morfy wygenerowane z PRAWDZIWEJ pary zdjęć AdresFlow (start_image =
    # zdjęcie przed, end_image = zdjęcie po), więc pierwsza i ostatnia klatka
    # to realny materiał, a model dorabia tylko przejście między nimi.
    #
    # Wszystkie są POZIOME i przechodzą przez `frame916.py`, bo `build_video()`
    # przycina do 9:16 po środku — na zdjęciu wnętrza zostawiłoby to 31 %
    # szerokości i wycięło pół pokoju. Stąd `frame-*.mp4` w build/screens/.
    "hs-salon":     "frame-hs1-v2.mp4",
    "hs-kuchnia":   "frame-hs2-v2.mp4",
    "hs-cegla":     "frame-hs3-v2.mp4",
    "hs-czwarty":   "frame-hs4-v2.mp4",
    "remont-pokoj": "frame-remont1-v2.mp4",
    "dzialka-dom":  "frame-dzialka.mp4",
    "dzialka-dron": "frame-dron.mp4",
    "rzut-3d":      "frame-rzut3d-1.mp4",
    # Plansze porównawcze — dwa nieruchome kadry jeden nad drugim.
    # To na nich widz sprawdza meble sztuka po sztuce, a nie na morfie.
    "hs-salon-cmp":   "frame-hs1-v2-split.mp4",
    "hs-kuchnia-cmp": "frame-hs2-v2-split.mp4",
    "remont-cmp":     "frame-remont-split.mp4",
    "dzialka-cmp":    "frame-dzialka-split.mp4",
    # Siatki zdjęć: wejście i wynik.
    "gal-przed": "frame-galeria-przed-v2.mp4",
    "gal-po":    "frame-galeria-po-v2.mp4",
    # ── Materiał v2 (2026-09-05) ──────────────────────────────────────────
    # Nowe pary od właściciela: 4000x2252 zamiast 1600x900 i mocniejsza
    # transformacja. Stare klucze zostają, bo zbudowano na nich spoty 15–21.
    "hs1-v2": "frame-hs1-v2.mp4",
    "hs2-v2": "frame-hs2-v2.mp4",
    "hs3-v2": "frame-hs3-v2.mp4",
    "hs4-v2": "frame-hs4-v2.mp4",
    "hs1-v2-cmp": "frame-hs1-v2-split.mp4",
    "hs2-v2-cmp": "frame-hs2-v2-split.mp4",
    "remont1-v2": "frame-remont1-v2.mp4",
    "remont2-v2": "frame-remont2-v2.mp4",
    # Łańcuch trzech stanów JEDNEGO kadru: zagracone → puste → urządzone.
    "znika1":  "frame-znika1.mp4",
    "stawia1": "frame-stawia1.mp4",
    "znika2":  "frame-znika2.mp4",
    "stawia2": "frame-stawia2.mp4",
    "pusty-cmp": "frame-pusty1-split.mp4",
    # Rendery 3D rzutów — prawdziwy wynik produktu, orbita kamery.
    "rzut3d-1": "frame-rzut3d-1.mp4",
    "rzut3d-2": "frame-rzut3d-2.mp4",
    "rzut3d-3": "frame-rzut3d-3.mp4",
    # Odsłonięcia różdżką — liczone lokalnie z pary zdjęć, 0 kredytów.
    "wand-hs1":    "frame-wand-hs1.mp4",
    "wand-hs2":    "frame-wand-hs2.mp4",
    "wand-remont": "frame-wand-remont.mp4",
    "wand-pusty":  "frame-wand-pusty.mp4",

    # Nowe ujęcia aktorskie.
    "laptop": "raw-laptop-zamyka.mp4",   # agent zamyka laptopa i patrzy w kamerę
    "noc":    "raw-agent-noc.mp4",       # agent nocą przy monitorze, stos wydruków
}

# Scenariusze kampanii. Każdy: własny plik lektora `vo-<klucz>.mp3` w assets/voice/
# + lista fraz (napis + ujęcie). Kolejność wpisów musi odpowiadać kolejności
# fraz wykrytych w pliku lektora — skrypt to weryfikuje.
STORIES = {
    # Rzut 3D z kartki — pełny łuk narracyjny
    "story": {
     "eyebrow": "RZUT 3D Z KARTKI",
     "end": ("AdresFlow", "Pierwsze rzuty 3D za darmo", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Znowu rzut", "na kartce?"],          "accent": 1, "shot": "agent"},
        {"lines": ["899 zł u grafika.", "Tydzień."],     "accent": 0, "shot": "grafik"},
        {"lines": ["Wrzuć zdjęcie."],                    "accent": 0, "shot": "morph"},
        {"lines": ["Render 3D", "w 60 sekund."],         "accent": 1, "shot": "morph"},
        {"lines": ["Pokaż, jak", "naprawdę wygląda."],   "accent": 0, "shot": "mieszkanie"},
        # CTA i kredyty w jednej frazie — nowy lektor mówi to jednym zdaniem,
        # więc `silencedetect` nie ma gdzie ciąć.
        {"lines": ["Wejdź na AdresFlow.", "15 kredytów za darmo."], "accent": 1, "shot": "tablet"},
    ]},
    # Home staging — ekipa remontowa kontra jedno zdjęcie
    "hs": {
     "eyebrow": "HOME STAGING AI",
     "end": ("AdresFlow", "Home staging w minutę", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Mieszkanie", "jak sprzed dekady?"],   "accent": 1, "shot": "hs"},
        {"lines": ["Sprzątanie."],                        "accent": 0, "shot": "ekipa"},
        {"lines": ["Wynoszenie rzeczy."],                 "accent": 0, "shot": "ekipa"},
        {"lines": ["Cały dzień.", "A zdjęcia i tak słabe."], "accent": 1, "shot": "ekipa"},
        {"lines": ["Jedno zdjęcie.", "Home staging AI."], "accent": 1, "shot": "hs"},
        {"lines": ["Za darmo.", "15 kredytów."],          "accent": 0, "shot": "mieszkanie"},
    ]},
    # Działka — klient nie widzi domu na trawie
    "dz": {
     "eyebrow": "ZABUDOWA DZIAŁEK AI",
     "end": ("AdresFlow", "Pokaż potencjał działki", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Sprzedajesz", "działkę?"],           "accent": 1, "shot": "dzialka"},
        {"lines": ["Klient widzi trawę.", "Nie dom."],   "accent": 0, "shot": "dzialka"},
        {"lines": ["Zamiast czekać", "na budowę."],      "accent": 0, "shot": "budowa"},
        {"lines": ["Pokaż zabudowę", "w minutę."],       "accent": 1, "shot": "dzialka"},
        {"lines": ["Wejdź na AdresFlow."],               "accent": 0, "shot": "spacer"},
        {"lines": ["15 kredytów", "za darmo."],          "accent": 0, "shot": "spacer"},
    ]},
    # UGC talking head — agentka opisuje to, co widać na przebitkach.
    #
    # KWESTIE PISZ W CZASIE TERAŹNIEJSZYM I TRYBIE ROZKAZUJĄCYM.
    # Angielski czas przeszły („I took") jest bezrodzajowy, ale polski już nie —
    # dubbing musi wtedy wybrać rodzaj i wybiera MĘSKI, co przy kobiecie na
    # ekranie dyskwalifikuje materiał. „Biorę / przeciągam / mam / skończ"
    # nie mają rodzaju i przechodzą przez tłumaczenie bezpiecznie.
    "ugc": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Pierwsze generacje za darmo", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Ile razy czekasz", "na rzut 3D?"],      "accent": 1, "shot": "agentka"},
        {"lines": ["Robię zdjęcie.", "Mam rzut 3D."],       "accent": 1, "shot": "morph"},
        {"lines": ["Zagracony pokój..."],                    "accent": 0, "shot": "hs"},
        {"lines": ["...wygląda jak nowy."],                  "accent": 0, "shot": "hs"},
        {"lines": ["Pusta działka?", "Już widzisz dom."],   "accent": 1, "shot": "dzialka"},
    ]},
    # Przekrojowy — cały dzień agenta i całe Studio AI w jednym spocie
    "full": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Studio AI dla agentów nieruchomości", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Jesteś agentem", "nieruchomości."],   "accent": 1, "shot": "mieszkanie"},
        {"lines": ["Jeździsz.", "Fotografujesz."],        "accent": 0, "shot": "agent"},
        {"lines": ["I walczysz", "z grafiką."],           "accent": 1, "shot": "grafik"},
        {"lines": ["AdresFlow", "robi to za Ciebie."],    "accent": 0, "shot": "tablet"},
        {"lines": ["Home staging", "ze zdjęcia."],        "accent": 0, "shot": "hs"},
        {"lines": ["Rzut 3D", "z kartki."],               "accent": 0, "shot": "morph"},
        {"lines": ["Zabudowa", "działki."],               "accent": 0, "shot": "dzialka"},
        {"lines": ["Wszystko", "w minutę."],              "accent": 1, "shot": "mieszkanie"},
        {"lines": ["Za darmo.", "15 kredytów."],          "accent": 0, "shot": "tablet"},
    ]},
    # ── Funkcje ekranowe ─────────────────────────────────────────────────────
    # Trzy spoty poniżej różnią się konstrukcją od powyższych: nie ma tu
    # transformacji obrazu (przed/po), więc dowodem nie jest ładny wynik, tylko
    # LICZBA KROKÓW. Ujęcie bólu (stara metoda) → ekran produktu → CTA.
    "kw": {
     "eyebrow": "KSIĘGA WIECZYSTA",
     "end": ("AdresFlow", "Księga wieczysta w jednym wklejeniu", "Odbierz 15 kredytów"),
     "script": [
        # Lektor pauzuje na przecinkach, więc „Portal, captcha, cztery działy"
        # rozpada się na trzy frazy — napisy idą za tym, staccato bije zdanie.
        {"lines": ["Znowu przepisujesz", "numer księgi?"],   "accent": 1, "shot": "portal"},
        {"lines": ["Portal."],                               "accent": 0, "shot": "portal"},
        {"lines": ["Captcha."],                              "accent": 0, "shot": "portal"},
        {"lines": ["Cztery działy."],                        "accent": 1, "shot": "portal"},
        {"lines": ["Jedno wklejenie."],                      "accent": 1, "shot": "ekran-kw"},
        {"lines": ["Zamiast dziesięciu", "kliknięć."],       "accent": 1, "shot": "ekran-kw"},
        {"lines": ["Powierzchnia,", "właściciel, hipoteka."], "accent": 0, "shot": "ekran-kw"},
        {"lines": ["Wszystko", "na jednym ekranie."],        "accent": 1, "shot": "ekran-kw"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "tablet"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "tablet"},
    ]},
    "wycena": {
     "eyebrow": "WYCENA NIERUCHOMOŚCI",
     "end": ("AdresFlow", "Wycena z rejestru — za 0 kredytów", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Klient pyta,", "ile warte jest mieszkanie."], "accent": 1, "shot": "niewiem"},
        {"lines": ["Zgadujesz albo", "dzwonisz po kolegach."],    "accent": 0, "shot": "niewiem"},
        {"lines": ["Wpisujesz adres."],                          "accent": 0, "shot": "ekran-wyc"},
        # Cały kontrast na JEDNEJ planszy, wchodzącej na pointę.
        # Rozbity na dwie kolejne plansze („Ceny z aktów notarialnych." znika,
        # zostaje samo „Nie z ogłoszeń.") czytał się jak urwane zdanie — pierwsza
        # połowa myśli gaśnie dokładnie wtedy, gdy pada druga.
        {"lines": ["Ceny z aktów notarialnych.", "Nie z ogłoszeń."], "accent": 1, "shot": "ekran-wyc"},
        {"lines": ["Ceny z aktów notarialnych.", "Nie z ogłoszeń."], "accent": 1, "shot": "ekran-wyc"},
        {"lines": ["Mediana, rozkład,", "transakcje z okolicy."], "accent": 0, "shot": "ekran-wyc"},
        {"lines": ["Za zero kredytów."],                         "accent": 1, "shot": "ekran-wyc"},
        {"lines": ["Odbierz 15 kredytów", "na start."],          "accent": 0, "shot": "tablet"},
    ]},
    "oferta": {
     "eyebrow": "KREATOR OFERTY",
     "end": ("AdresFlow", "Gotowe ogłoszenie w cztery kroki", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Oferta w Wordzie,", "zdjęcia osobno."],  "accent": 1, "shot": "wydruki"},
        {"lines": ["Opis pisany", "od zera."],               "accent": 0, "shot": "wydruki"},
        {"lines": ["Godzina roboty", "na jedno mieszkanie."], "accent": 1, "shot": "wydruki"},
        {"lines": ["Cztery kroki."],                         "accent": 1, "shot": "ekran-of"},
        # To samo co przy wycenie: wyliczanka rozbita na dwie plansze
        # („Adres, dane, zdjęcia…" / „…opis.") czyta się jak dwa urwane kawałki.
        # Wielokropek tego nie ratuje — cała lista wchodzi na ostatnie słowo.
        {"lines": ["Adres, dane,", "zdjęcia, opis."],        "accent": 1, "shot": "ekran-of"},
        {"lines": ["Adres, dane,", "zdjęcia, opis."],        "accent": 1, "shot": "ekran-of"},
        {"lines": ["Gotowe ogłoszenie", "do wysłania."],     "accent": 1, "shot": "ekran-of"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "tablet"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "tablet"},
    ]},

    # ── Kampania „całe Studio AI" (2026-09-01) ───────────────────────────
    # Różnica wobec spotów wyżej: bohaterem nie jest ujęcie aktorskie, tylko
    # PRAWDZIWA para zdjęć klienta. Dlatego prawie każda fraza siedzi na
    # transformacji albo na planszy porównawczej, a ujęcia z ludźmi są
    # wyłącznie klamrą.

    # Home staging — najmocniejszy zarzut wobec branży („to oszustwo")
    # rozbrojony wprost: pokazujemy, że meble są te same.
    "meble": {
     "eyebrow": "HOME STAGING AI",
     "end": ("AdresFlow", "Home staging z Twojego zdjęcia", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Nie dodaliśmy", "ani jednego mebla."],   "accent": 1, "shot": "hs-salon"},
        {"lines": ["Ta sama kanapa."],                       "accent": 0, "shot": "hs-salon-cmp"},
        {"lines": ["Ten sam stół."],                         "accent": 0, "shot": "hs-salon-cmp"},
        {"lines": ["Ta sama kuchnia."],                      "accent": 0, "shot": "hs-salon-cmp"},
        {"lines": ["Zniknął bałagan,", "przyszło światło."], "accent": 1, "shot": "hs-kuchnia"},
        {"lines": ["Nie chodzi o to,", "żeby zrobić inne."], "accent": 0, "shot": "hs-cegla"},
        {"lines": ["Tylko żeby pokazać", "to z najlepszej strony."], "accent": 1, "shot": "hs-cegla"},
        {"lines": ["Wgrywasz zdjęcia."],                     "accent": 0, "shot": "gal-przed"},
        {"lines": ["Dostajesz gotowe."],                     "accent": 1, "shot": "gal-po"},
        {"lines": ["Nie okłamujesz."],                       "accent": 0, "shot": "hs-czwarty"},
        {"lines": ["Pokazujesz lepiej."],                    "accent": 1, "shot": "hs-czwarty"},
        # Lektor robi pauzę WEWNĄTRZ „Adres Flow" (nazwa jest zapisana jako dwa
        # słowa, żeby nie przeczytał jej po angielsku), więc CTA rozpada się na
        # dwie frazy. Napisy idą za tym wielokropkiem zamiast walczyć z głosem.
        {"lines": ["Wejdź na…"],                             "accent": 0, "shot": "hs-kuchnia"},
        {"lines": ["…AdresFlow."],                           "accent": 1, "shot": "hs-kuchnia"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 1, "shot": "hs-kuchnia"},
    ]},

    # Przekrojowy pod zimny ruch — otwarcie zakazem („nie przewijaj"),
    # potem cztery transformacje po jednej frazie każda.
    "skrzynka": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Skrzynka z narzędziami dla agenta", "Odbierz 15 kredytów"),
     "script": [
        # Lektor pauzuje po „Słuchaj," — dwie frazy, ale JEDNA plansza:
        # `caption_runs()` scala sąsiednie napisy o tej samej treści, więc karta
        # wisi przez całe zawołanie. Samo „Słuchaj…" na osobnej planszy przez
        # pół sekundy czytałoby się jak usterka.
        # („Słuchaj," jest w tekście nie dla rytmu, a dlatego, że bez niego
        # synteza czyta „agencie" jako angielskie „Agency" — zmierzone.)
        {"lines": ["Agencie", "nieruchomości."],             "accent": 1, "shot": "noc"},
        {"lines": ["Agencie", "nieruchomości."],             "accent": 1, "shot": "noc"},
        {"lines": ["Nie przewijaj."],                        "accent": 1, "shot": "noc"},
        {"lines": ["Pokażę Ci coś,", "czego nie zrobi CRM."], "accent": 1, "shot": "noc"},
        {"lines": ["Zwykłe zdjęcie."],                       "accent": 0, "shot": "hs-salon"},
        {"lines": ["Kartka z rzutem."],                      "accent": 0, "shot": "rzut-3d"},
        {"lines": ["Pusty pokój."],                          "accent": 0, "shot": "remont-pokoj"},
        {"lines": ["Działka z trawą."],                      "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["To nie jest", "kolejny system."],        "accent": 1, "shot": "laptop"},
        {"lines": ["To skrzynka narzędzi", "dla agenta."],   "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 1, "shot": "laptop"},
    ]},

    # Ból „dziesięć otwartych zakładek" — staccato nazw narzędzi na jednym
    # ujęciu, potem to samo w jednym miejscu.
    "zakladki": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Wszystko w jednym miejscu", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Agencie", "nieruchomości."],             "accent": 1, "shot": "noc"},
        {"lines": ["Ile masz teraz", "otwartych zakładek?"], "accent": 1, "shot": "noc"},
        {"lines": ["Wycena."],                               "accent": 0, "shot": "ekran-wyc"},
        {"lines": ["Mapa."],                                 "accent": 0, "shot": "dzialka-cmp"},
        {"lines": ["Księga wieczysta."],                     "accent": 0, "shot": "ekran-kw"},
        {"lines": ["Zdjęcia."],                              "accent": 0, "shot": "gal-przed"},
        {"lines": ["Grafika."],                              "accent": 0, "shot": "wydruki"},
        {"lines": ["A gdyby to było", "w jednym miejscu?"],  "accent": 1, "shot": "laptop"},
        {"lines": ["Home staging", "ze zwykłego zdjęcia."],  "accent": 1, "shot": "hs-salon"},
        {"lines": ["Rzut 3D", "z kartki."],                  "accent": 1, "shot": "rzut-3d"},
        {"lines": ["Zabudowa działki."],                     "accent": 1, "shot": "dzialka-dom"},
        {"lines": ["Po co Ci 10 narzędzi,", "skoro możesz mieć jedno?"], "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "laptop"},
    ]},

    # Otwarcie rozmową na telefonie — ekran z `screens/messenger/`, nie ujeciem.
    # Klip hooka jest dłuższy (7,2 s) niż przypisane mu frazy, więc `build_video()`
    # go ściśnie; to jest zamierzone — przyspieszona rozmowa czyta się lepiej niż
    # zwolniona (patrz MAX_SLOW).
    "czekanie": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Ogłoszenie gotowe w minuty", "Odbierz 15 kredytów"),
     "script": [
        # Nad rozmową NIE MA napisów. Plansza lektora siedzi na y=1330, czyli
        # dokładnie na ostatnich chmurkach — a rozmowa jest jedynym ujęciem,
        # które widz czyta. Tekst na tekście wygrywa tylko jeden i przegrywa
        # oba. Narrację niesie tu głos, a nie plansza.
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        # Rozmycie zdejmuje z kadru tekst i robi miejsce dla planszy — a przy
        # okazji mówi „nieważne, kto to napisał, ważne że każdemu".
        {"lines": ["Każdy agent", "to przeżywa."],           "accent": 1, "shot": "ekran-wa-blur"},
        {"lines": ["Czekanie", "na zdjęcia."],               "accent": 1, "shot": "gal-przed"},
        {"lines": ["Na opis."],                              "accent": 0, "shot": "wydruki"},
        {"lines": ["Na grafikę."],                           "accent": 0, "shot": "noc"},
        {"lines": ["Wgraj zdjęcia."],                        "accent": 0, "shot": "hs-salon"},
        {"lines": ["Home staging", "w minutę."],             "accent": 1, "shot": "hs-kuchnia"},
        {"lines": ["Rzut 3D", "z kartki."],                  "accent": 1, "shot": "rzut-3d"},
        {"lines": ["Gotowe, zanim", "odpiszesz."],           "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "laptop"},
    ]},

    # ── Warianty B — patrz komentarz przy VO_TEXT ────────────────────────
    # Plansze końcowe i CTA celowo IDENTYCZNE z wariantami A: w teście A/B
    # zmienną ma być hook, a nie wszystko naraz.
    "meble-b": {
     "eyebrow": "HOME STAGING AI",
     "end": ("AdresFlow", "Home staging z Twojego zdjęcia", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Dlaczego po tym ogłoszeniu", "nikt nie dzwoni?"], "accent": 1, "shot": "hs-salon"},
        {"lines": ["Nie dodaliśmy", "ani jednego mebla."],   "accent": 1, "shot": "hs-salon"},
        {"lines": ["Ta sama kanapa."],                       "accent": 0, "shot": "hs-salon-cmp"},
        {"lines": ["Ten sam stół."],                         "accent": 0, "shot": "hs-salon-cmp"},
        {"lines": ["Ta sama kuchnia."],                      "accent": 0, "shot": "hs-salon-cmp"},
        {"lines": ["Zniknął bałagan,", "przyszło światło."], "accent": 1, "shot": "hs-kuchnia"},
        {"lines": ["Nie chodzi o to,", "żeby zrobić inne."], "accent": 0, "shot": "hs-cegla"},
        {"lines": ["Tylko żeby pokazać", "to z najlepszej strony."], "accent": 1, "shot": "hs-cegla"},
        {"lines": ["Wgrywasz zdjęcia."],                     "accent": 0, "shot": "gal-przed"},
        {"lines": ["Dostajesz gotowe."],                     "accent": 1, "shot": "gal-po"},
        {"lines": ["Nie okłamujesz."],                       "accent": 0, "shot": "hs-czwarty"},
        {"lines": ["Pokazujesz lepiej."],                    "accent": 1, "shot": "hs-czwarty"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "hs-kuchnia"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 1, "shot": "hs-kuchnia"},
    ]},
    "skrzynka-b": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Skrzynka z narzędziami dla agenta", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Ile ofert straciłeś", "przez czekanie na grafika?"], "accent": 1, "shot": "noc"},
        {"lines": ["Nie przewijaj."],                        "accent": 1, "shot": "noc"},
        {"lines": ["Pokażę Ci coś,", "czego nie zrobi CRM."], "accent": 1, "shot": "noc"},
        {"lines": ["Zwykłe zdjęcie."],                       "accent": 0, "shot": "hs-salon"},
        {"lines": ["Kartka z rzutem."],                      "accent": 0, "shot": "rzut-3d"},
        {"lines": ["Pusty pokój."],                          "accent": 0, "shot": "remont-pokoj"},
        {"lines": ["Działka z trawą."],                      "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["To nie jest", "kolejny system."],        "accent": 1, "shot": "laptop"},
        {"lines": ["To skrzynka narzędzi", "dla agenta."],   "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 1, "shot": "laptop"},
    ]},
    "zakladki-b": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Wszystko w jednym miejscu", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Ile czasu dziś zeszło", "na przeklikiwaniu?"], "accent": 1, "shot": "noc"},
        {"lines": ["Wycena."],                               "accent": 0, "shot": "ekran-wyc"},
        {"lines": ["Mapa."],                                 "accent": 0, "shot": "dzialka-cmp"},
        {"lines": ["Księga wieczysta."],                     "accent": 0, "shot": "ekran-kw"},
        {"lines": ["Zdjęcia."],                              "accent": 0, "shot": "gal-przed"},
        {"lines": ["Grafika."],                              "accent": 0, "shot": "wydruki"},
        {"lines": ["A gdyby to było", "w jednym miejscu?"],  "accent": 1, "shot": "laptop"},
        {"lines": ["Home staging", "ze zwykłego zdjęcia."],  "accent": 1, "shot": "hs-salon"},
        {"lines": ["Rzut 3D", "z kartki."],                  "accent": 1, "shot": "rzut-3d"},
        {"lines": ["Zabudowa działki."],                     "accent": 1, "shot": "dzialka-dom"},
        {"lines": ["Po co Ci 10 narzędzi,", "skoro możesz mieć jedno?"], "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "laptop"},
    ]},
    "potencjal-b": {
     "eyebrow": "DZIAŁKI AI",
     "end": ("AdresFlow", "Pokaż potencjał działki", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Klient obejrzał działkę", "i nie oddzwonił."], "accent": 1, "shot": "dzialka-dron"},
        {"lines": ["Bo widział", "samą trawę."],             "accent": 1, "shot": "dzialka-dron"},
        {"lines": ["Pokaż mu granice."],                     "accent": 1, "shot": "dzialka-cmp"},
        # Lektor pauzuje na przecinku — napisy idą za nim wielokropkiem.
        {"lines": ["A potem pokaż…"],                        "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["…co może powstać."],                     "accent": 1, "shot": "dzialka-dom"},
        {"lines": ["Dom."],                                  "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["Podjazd."],                              "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["Ogród."],                                "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["To wciąż", "ta sama działka."],          "accent": 1, "shot": "spacer"},
        {"lines": ["Tylko widać", "na niej przyszłość."],    "accent": 1, "shot": "spacer"},
        {"lines": ["Nie sprzedawaj", "metrów kwadratowych."], "accent": 1, "shot": "budowa"},
        {"lines": ["Sprzedawaj możliwości."],                "accent": 1, "shot": "budowa"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "spacer"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "spacer"},
    ]},
    "czekanie-b": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Ogłoszenie gotowe w minuty", "Odbierz 15 kredytów"),
     "script": [
        # Nad rozmową bez napisów — patrz komentarz w wariancie A.
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa"},
        {"lines": ["Każdy agent", "to przeżywa."],           "accent": 1, "shot": "ekran-wa-blur"},
        {"lines": ["Czekanie", "na zdjęcia."],               "accent": 1, "shot": "gal-przed"},
        {"lines": ["Na opis."],                              "accent": 0, "shot": "wydruki"},
        {"lines": ["Na grafikę."],                           "accent": 0, "shot": "noc"},
        {"lines": ["Wgraj zdjęcia."],                        "accent": 0, "shot": "hs-salon"},
        {"lines": ["Home staging", "w minutę."],             "accent": 1, "shot": "hs-kuchnia"},
        {"lines": ["Rzut 3D", "z kartki."],                  "accent": 1, "shot": "rzut-3d"},
        {"lines": ["Gotowe, zanim", "odpiszesz."],           "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "laptop"},
    ]},

    # Otwarcie POWIADOMIENIEM: baner na wygaszonym ekranie, dopiero potem
    # otwiera się rozmowa. Widz rozpoznaje ten kadr, zanim zdąży pomyśleć, że
    # ogląda reklamę — a powiadomienie ma tę przewagę nad samą rozmową, że jest
    # jednym zdaniem, więc czyta się je w całości w ułamku sekundy.
    #
    # Pierwsze sześć fraz idzie na JEDNYM ujęciu (powiadomienie + rozmowa to
    # jeden klip), bez napisów — patrz komentarz w „czekanie".
    "powiadomienie": {
     "eyebrow": "STUDIO AI",
     "end": ("AdresFlow", "Ogłoszenie gotowe w minuty", "Odbierz 15 kredytów"),
     "script": [
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa-notif"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa-notif"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa-notif"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa-notif"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa-notif"},
        {"lines": [],                                        "accent": 0, "shot": "ekran-wa-notif"},
        {"lines": ["Każdy agent", "to przeżywa."],           "accent": 1, "shot": "ekran-wa-blur"},
        {"lines": ["Czekanie", "na zdjęcia."],               "accent": 1, "shot": "gal-przed"},
        {"lines": ["Na opis."],                              "accent": 0, "shot": "wydruki"},
        {"lines": ["Na grafikę."],                           "accent": 0, "shot": "noc"},
        {"lines": ["Wgraj zdjęcia."],                        "accent": 0, "shot": "hs-salon"},
        {"lines": ["Home staging", "w minutę."],             "accent": 1, "shot": "hs-kuchnia"},
        {"lines": ["Rzut 3D", "z kartki."],                  "accent": 1, "shot": "rzut-3d"},
        {"lines": ["Gotowe, zanim", "odpiszesz."],           "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "laptop"},
    ]},

    # ── Materiał v2: meble znikają i wracają ─────────────────────────────
    # Cała siła tego spotu polega na tym, że to JEDEN kadr w trzech stanach.
    # Pusty pokój i home staging przyszły z produkcji jako to samo ujęcie,
    # więc widz nie ogląda dwóch różnych mieszkań podanych obok siebie.
    "znikanie": {
     "eyebrow": "PUSTY POKÓJ + HOME STAGING",
     "end": ("AdresFlow", "Jedno zdjęcie, dwa narzędzia", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Patrz, co dzieje się", "z tym pokojem."],  "accent": 1, "shot": "znika1"},
        {"lines": ["Meble znikają", "jedne po drugich."],      "accent": 1, "shot": "znika1"},
        {"lines": ["Zostają same ściany."],                    "accent": 1, "shot": "pusty-cmp"},
        {"lines": ["A teraz uwaga."],                          "accent": 0, "shot": "stawia1"},
        {"lines": ["Wracają."],                                "accent": 1, "shot": "stawia1"},
        {"lines": ["Tylko zupełnie inne."],                    "accent": 1, "shot": "stawia1"},
        {"lines": ["To samo zdjęcie.", "Dwa narzędzia."],      "accent": 1, "shot": "hs1-v2-cmp"},
        {"lines": ["Pusty pokój", "pokazuje metraż."],         "accent": 1, "shot": "znika2"},
        {"lines": ["Home staging", "pokazuje potencjał."],     "accent": 1, "shot": "stawia2"},
        {"lines": ["Wejdź na AdresFlow."],                     "accent": 0, "shot": "hs2-v2"},
        {"lines": ["15 kredytów", "za darmo."],                "accent": 0, "shot": "hs2-v2"},
    ]},

    # ── Materiał v2: różdżka ─────────────────────────────────────────────
    # Odsłonięcie liczone lokalnie (`tools/wand.py`), nie modelem. Przekaz
    # jest inny niż w „znikaniu": tam widać PROCES, tu SPRAWCZOŚĆ — jedno
    # dotknięcie i zmiana rozchodzi się falą.
    "rozdzka": {
     "eyebrow": "HOME STAGING AI",
     "end": ("AdresFlow", "Jedno dotknięcie zdjęcia", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Dotknij zdjęcia."],                        "accent": 1, "shot": "wand-hs1"},
        {"lines": ["I to wszystko."],                          "accent": 1, "shot": "wand-hs1"},
        {"lines": ["Bałagan znika."],                          "accent": 1, "shot": "wand-hs2"},
        {"lines": ["Światło się poprawia."],                   "accent": 1, "shot": "wand-hs2"},
        {"lines": ["Mieszkanie wygląda tak,", "jak powinno."], "accent": 1, "shot": "wand-remont"},
        {"lines": ["Bez fotografa."],                          "accent": 0, "shot": "noc"},
        {"lines": ["Bez grafika."],                            "accent": 0, "shot": "wydruki"},
        {"lines": ["Bez czekania", "trzech dni."],             "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                     "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],                "accent": 0, "shot": "laptop"},
    ]},

    # Nowy kąt: „odłóż edytory grafiki, rób to z jednego miejsca".
    # Bohaterem jest Zaznacz działkę — narzędzie ZA DARMO, którego efekt agent
    # robił kiedyś ręcznie: obrys, tabliczka, eksport, poprawki.
    #
    # UWAGA copy: świadomie NIE wymieniamy Canvy ani żadnej marki z nazwy.
    # Nazwanie konkurenta czyni z tego reklamę porównawczą — w UE legalną, ale
    # tylko gdy jest obiektywna i nie dyskredytuje, a regulaminy Meta i TikToka
    # dokładają swoje ograniczenia. „Program graficzny" nosi ten sam sens bez
    # tej ekspozycji. Podmiana na markę to decyzja właściciela, nie montażu.
    "canva": {
     "eyebrow": "ZAZNACZ DZIAŁKĘ",
     "end": ("AdresFlow", "Dziesięć narzędzi w jednym miejscu", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Obrys działki", "na zdjęciu."],          "accent": 1, "shot": "dzialka-cmp"},
        {"lines": ["Tabliczka z adresem", "i ceną."],        "accent": 1, "shot": "dzialka-cmp"},
        {"lines": ["Kiedyś robiłeś to", "w programie graficznym."], "accent": 1, "shot": "noc"},
        {"lines": ["Kilka godzin,", "żeby wyglądało znośnie."], "accent": 1, "shot": "wydruki"},
        {"lines": ["I trzeba było", "być grafikiem."],       "accent": 1, "shot": "wydruki"},
        {"lines": ["Teraz trzy kliknięcia."],                "accent": 1, "shot": "dzialka-cmp"},
        {"lines": ["To samo", "z home stagingiem."],         "accent": 1, "shot": "hs-salon"},
        {"lines": ["Z rzutem 3D."],                          "accent": 0, "shot": "rzut-3d"},
        {"lines": ["Z zabudową działki."],                   "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["Jedno miejsce", "zamiast pięciu programów."], "accent": 1, "shot": "laptop"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "laptop"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "laptop"},
    ]},

    # Działka — dwa narzędzia w jednym łuku: zaznaczenie granic (za darmo)
    # i wizualizacja zabudowy. Plansza porównawcza niesie oznaczenie
    # „WIZUALIZACJA", bo pokazujemy stan, którego jeszcze nie ma.
    "potencjal": {
     "eyebrow": "DZIAŁKI AI",
     "end": ("AdresFlow", "Pokaż potencjał działki", "Odbierz 15 kredytów"),
     "script": [
        {"lines": ["Widzisz tylko", "działkę?"],             "accent": 1, "shot": "dzialka-dron"},
        {"lines": ["Twój klient też."],                      "accent": 0, "shot": "dzialka-dron"},
        {"lines": ["Pokaż mu granice."],                     "accent": 1, "shot": "dzialka-cmp"},
        {"lines": ["A potem pokaż,", "co może powstać."],    "accent": 1, "shot": "dzialka-dom"},
        {"lines": ["Dom."],                                  "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["Podjazd."],                              "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["Ogród."],                                "accent": 0, "shot": "dzialka-dom"},
        {"lines": ["To wciąż", "ta sama działka."],          "accent": 1, "shot": "spacer"},
        {"lines": ["Tylko widać", "na niej przyszłość."],    "accent": 1, "shot": "spacer"},
        {"lines": ["Nie sprzedawaj", "metrów kwadratowych."], "accent": 1, "shot": "budowa"},
        {"lines": ["Sprzedawaj możliwości."],                "accent": 1, "shot": "budowa"},
        {"lines": ["Wejdź na AdresFlow."],                   "accent": 0, "shot": "spacer"},
        {"lines": ["15 kredytów", "za darmo."],              "accent": 0, "shot": "spacer"},
    ]},
}


def dur(path):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())


def build_timeline(vo_path, script):
    """Timeline z granic fraz wykrytych w pliku lektora."""
    phrases = detect_phrases(vo_path, want=len(script))
    if len(phrases) != len(script):
        raise SystemExit(
            f"Wykryto {len(phrases)} fraz, a scenariusz ma {len(script)} wpisów.\n"
            f"Granice: {[(round(a,2), round(b,2)) for a, b in phrases]}\n"
            f"Dostrój SIL_DB / SIL_MIN albo dopasuj scenariusz.")
    tl = [{**seg, "start": a, "end": b, "dur": b - a}
          for seg, (a, b) in zip(script, phrases)]
    total = dur(vo_path) + TAIL
    tl.append({"lines": [], "accent": 0, "shot": "end",
               "start": dur(vo_path), "end": total, "dur": TAIL})
    return tl, total


def make_brand(key, cfg):
    """Chrome (eyebrow + znak) i endcard w wariancie danego narzędzia.

    Bez tego wszystkie spoty dziedziczyłyby eyebrow „RZUT 3D Z KARTKI"
    i planszę końcową rzutu 3D, niezależnie od reklamowanej funkcji.
    """
    ch = brand.blank()
    brand.eyebrow(ch, cfg["eyebrow"])
    brand.watermark(ch)
    ch.save(f"{OV}/{key}-chrome.png")
    brand.endcard(*cfg["end"]).save(f"{OV}/{key}-end.png")
    brand.ai_mark().save(f"{OV}/ai-mark.png")   # wspólna dla wszystkich spotów


def caption_runs(tl):
    """Frazy scalone w PRZEBIEGI napisu — sąsiednie frazy o tym samym napisie
    dostają jedno, ciągłe okno.

    Po co: jedna myśl bywa wypowiadana jako dwie frazy („Ceny z aktów
    notarialnych." + „Nie z ogłoszeń."). Rozbita na dwie kolejne plansze czyta
    się jak dwa urwane kawałki — pierwsza połowa gaśnie dokładnie wtedy, gdy
    pada druga. Przypisanie tego samego napisu obu frazom bez scalania dawało
    mrugnięcie: wygaszenie na `en - 0,10` i ponowne wejście 0,3 s później.

    Ujęć to NIE dotyczy — te nadal idą fraza po frazie, bo obraz ma się zmieniać
    częściej niż tekst.
    """
    runs = []
    for seg in tl:
        if runs and runs[-1]["lines"] == seg["lines"] \
                and runs[-1]["accent"] == seg["accent"]:
            runs[-1]["end"] = seg["end"]
        else:
            runs.append({"lines": seg["lines"], "accent": seg["accent"],
                         "start": seg["start"], "end": seg["end"]})
    return runs


def make_line_overlays(tl, key):
    """Napisy jako osobne warstwy — rozmiar dobrany do najdłuższej linii."""
    meta = {}
    for i, run in enumerate(caption_runs(tl)):
        if not run["lines"]:
            continue
        size = brand.fit_size(run["lines"])
        line_h = int(size * 1.30) + 18 + 16
        for j, txt in enumerate(run["lines"]):
            img, m = brand.line_layer(txt, size, accent=(j == run["accent"]),
                                      y_center=1330 + j * line_h)
            img.save(f"{TMP}/{key}-seg{i}-{j}.png")
            meta[f"{i}-{j}"] = m
    return meta


def build_video(tl, total, key):
    """Każde ujęcie rozciągane/skracane do sumy przypisanych mu fraz."""
    groups, cur = [], None
    for seg in tl:
        if cur and cur["shot"] == seg["shot"]:
            cur["end"] = seg["end"]
        else:
            cur = {"shot": seg["shot"], "start": seg["start"], "end": seg["end"]}
            groups.append(cur)
    # ujęcia muszą się stykać — luka między frazami należy do ujęcia z lewej
    for i in range(len(groups) - 1):
        groups[i]["end"] = groups[i + 1]["start"]
    groups[0]["start"] = 0.0
    groups[-1]["end"] = total

    parts = []
    for gi, g in enumerate(groups):
        want = g["end"] - g["start"]
        out = f"{TMP}/{key}-shot{gi}.mp4"
        if g["shot"] == "end":
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{want:.3f}",
                "-i", f"{OV}/{key}-end.png", "-filter_complex",
                f"[0:v]scale=2160:3840,zoompan=z='min(1.06,1+0.06*on/(30*{want:.3f}))':d=1:"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=30,setsar=1[v]",
                "-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                "-pix_fmt", "yuv420p", out], check=True)
        elif g["shot"] in SYNC_SHOTS:
            # mówiąca postać — wycinamy 1:1 z oryginału, bez zmiany tempa
            src = shot_path(SHOTS[g["shot"]])
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{g['start']:.3f}",
                "-t", f"{want:.3f}", "-i", src, "-filter_complex",
                f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"fps=30,setsar=1,eq=saturation=1.06:contrast=1.04,setpts=PTS-STARTPTS[v]",
                "-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                "-pix_fmt", "yuv420p", out], check=True)
        else:
            src = shot_path(SHOTS[g["shot"]])
            have = dur(src)
            pts = want / have
            base_v = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"fps=30,setsar=1,eq=saturation=1.06:contrast=1.04")
            if have / want > MAX_FAST:
                # Za DUŻO materiału na slot. Przyspieszenie ponad MAX_FAST czyta
                # się jak przewijanie, a nie jak montaż, więc bierzemy wycinek
                # o długości `want * MAX_FAST` i puszczamy go w tempie MAX_FAST.
                #
                # Domyślnie wycinek z KOŃCA ujęcia, bo tam siedzi wynik:
                # dojechana transformacja przed/po, gotowy ekran produktu,
                # domknięty gest aktora. W slocie krótszym niż dwie sekundy widz
                # i tak nie przeczyta procesu — ma zobaczyć rezultat.
                # Wyjątek: HEAD_SHOTS, gdzie treść narasta od pierwszej klatki.
                take = want * MAX_FAST
                ss = 0.0 if g["shot"] in HEAD_SHOTS else max(0.0, have - take)
                subprocess.run(["ffmpeg", "-y", "-v", "error",
                    "-ss", f"{ss:.3f}", "-t", f"{take:.3f}", "-i", src,
                    "-filter_complex",
                    f"[0:v]{base_v},setpts={1 / MAX_FAST:.5f}*(PTS-STARTPTS),"
                    f"trim=0:{want:.3f}[v]",
                    "-map", "[v]", "-c:v", "libx264", "-crf", "18",
                    "-preset", "medium", "-pix_fmt", "yuv420p", out], check=True)
            elif pts <= MAX_SLOW:
                # mieści się w dopuszczalnym spowolnieniu — jedno ujęcie
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src,
                    "-filter_complex",
                    f"[0:v]{base_v},setpts={pts:.5f}*PTS,trim=0:{want:.3f}[v]",
                    "-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-pix_fmt", "yuv420p", out], check=True)
            else:
                # Za mało materiału: zamiast slow motion (zabija dynamikę i hook)
                # tniemy na zbliżenie — druga część to ten sam materiał w zoomie.
                a = min(have / MAX_SLOW, want * 0.55)
                b = want - a
                pa, pb = a / (have * 0.55), b / (have * 0.45)
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", src,
                    "-filter_complex",
                    f"[0:v]{base_v},trim=0:{have * 0.55:.3f},setpts={pa:.5f}*(PTS-STARTPTS)"
                    f",trim=0:{a:.3f}[p1];"
                    f"[1:v]{base_v},trim={have * 0.55:.3f},setpts=PTS-STARTPTS,"
                    f"scale={int(W * ZOOM)}:{int(H * ZOOM)},crop={W}:{H},"
                    f"setpts={pb:.5f}*PTS,trim=0:{b:.3f}[p2];"
                    f"[p1][p2]concat=n=2:v=1[v]",
                    "-map", "[v]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-pix_fmt", "yuv420p", out], check=True)
        parts.append(out)

    with open(f"{TMP}/{key}-concat.txt", "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    base = f"{TMP}/{key}-base.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", f"{TMP}/{key}-concat.txt", "-c", "copy", base], check=True)
    return base


def build_audio(vo_path, total, key):
    """Lektor jest JEDNYM plikiem — dokładamy tylko ciszę pod endcard.

    `loudnorm` PODNOSI SAMPLE RATE — filtr pracuje wewnętrznie w wyższej
    częstotliwości i taką oddaje na wyjściu (u nas 96 kHz z materiału 44,1 kHz).
    Dokumentacja ffmpeg każe dawać po nim `aresample`; bez tego kontener dostaje
    AAC 96 kHz, a część dekoderów odtwarza go w złym tempie: ścieżka kończy się
    o kilka sekund za wcześnie i dźwięk rozjeżdża się z obrazem. Metadane pliku
    wyglądają przy tym POPRAWNIE, więc `ffprobe` niczego nie zgłasza.
    """
    out = f"{TMP}/{key}-voice.m4a"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vo_path,
                    "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad,atrim=0:{total:.3f}",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def compose(tl, meta, base, audio, total, key, music=None):
    """Nakłada chrome + napisy zsynchronizowane z frazami; opcjonalnie muzykę."""
    inputs = ["-i", base]
    chrome_idx = 1
    inputs += ["-loop", "1", "-t", f"{total + 0.6}", "-i", f"{OV}/{key}-chrome.png"]
    ai_idx = 2
    inputs += ["-loop", "1", "-t", f"{total + 0.6}", "-i", f"{OV}/ai-mark.png"]

    layers, idx = [], 3
    for i, run in enumerate(caption_runs(tl)):
        for j, _ in enumerate(run["lines"]):
            inputs += ["-loop", "1", "-t", f"{total + 0.6}",
                       "-i", f"{TMP}/{key}-seg{i}-{j}.png"]
            layers.append((idx, meta[f"{i}-{j}"], run["start"] + j * 0.10, run["end"]))
            idx += 1

    f = [f"[0:v]fps=30,setsar=1[base];"]
    end_start = tl[-1]["start"] - 0.3
    f.append(f"[{chrome_idx}:v]format=rgba,fade=t=in:st=0.15:d=0.4:alpha=1,"
             f"fade=t=out:st={end_start:.3f}:d=0.3:alpha=1[chr];")
    f.append(f"[base][chr]overlay=0:0[c0];")
    # Oznaczenie treści AI (art. 50 ust. 4 AI Act) — tylko na starcie.
    # „Najpóźniej przy pierwszej ekspozycji" jest spełnione, a znak nie siedzi
    # w kadrze przez cały spot. Wchodzi po chrome, żeby nie kolidowało z fade-in.
    f.append(f"[{ai_idx}:v]format=rgba,"
             f"fade=t=in:st={AI_MARK_IN:.2f}:d=0.35:alpha=1,"
             f"fade=t=out:st={AI_MARK_OUT:.2f}:d=0.5:alpha=1[aim];")
    f.append(f"[c0][aim]overlay=0:0:"
             f"enable='between(t,{AI_MARK_IN:.2f},{AI_MARK_OUT + 0.6:.2f})'[c1];")
    chain = "c1"

    for k, (ii, m, st, en) in enumerate(layers, start=2):
        sw = brand_pop(st, m["w"])
        sh = brand_pop(st, m["h"])
        f.append(f"[{ii}:v]format=rgba,scale=eval=frame:w={sw}:h={sh},"
                 f"fade=t=in:st={st:.3f}:d=0.14:alpha=1,"
                 f"fade=t=out:st={en - 0.10:.3f}:d=0.22:alpha=1[L{k}];")
        y = f"'{m['cy']}-h/2+if(lt(t,{st + 0.30:.3f}),({st + 0.30:.3f}-t)*80,0)'"
        f.append(f"[{chain}][L{k}]overlay=x='{m['cx']}-w/2':y={y}:"
                 f"enable='between(t,{st:.3f},{en + 0.12:.3f})'[c{k}];")
        chain = f"c{k}"

    fc = "".join(f).rstrip(";")
    final = os.path.join(BUILD, f"adresflow-{key}.mp4")

    # ── OBRAZ ─────────────────────────────────────────────────────────────
    # Ścieżka dźwiękowa powstaje ODDZIELNIE (niżej), a nie w tym samym
    # wywołaniu. Powód jest zmierzony, nie estetyczny: przy 24 wejściach
    # `-loop 1` obok dwóch wejść audio ffmpeg oddawał ścieżkę KRÓTSZĄ od
    # zadanej — plik raportował 27,44 s, a dekodował się do 21,3 s, czyli
    # lektor kończył się o sześć sekund przed obrazem. Ten sam łańcuch filtrów
    # uruchomiony na samych dwóch wejściach audio daje poprawne 27,4 s.
    # Metadane pliku wyglądały przy tym prawidłowo, więc ani `ffprobe`, ani
    # bramka niczego nie zgłaszały — wychodziło dopiero przy odsłuchu.
    #
    # CFR wymuszony jawnie. Bez tego wyjście wychodzi VFR: przy kilkunastu
    # wejściach `-loop 1` (chrome + linie napisów) ffmpeg dobiera klatkaż tak,
    # że obraz robi się dłuższy od lektora — napisy, wypalone na sztywnych
    # czasach, rozjeżdżają się ze słowami, a endcard puchnie z 3,2 s do kilku.
    silent = os.path.join(TMP, f"{key}-silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs,
                    "-filter_complex", fc, "-map", f"[{chain}]", "-an",
                    "-r", "30", "-fps_mode", "cfr", "-t", f"{total:.3f}",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-pix_fmt", "yuv420p", silent], check=True)

    # ── DŹWIĘK ────────────────────────────────────────────────────────────
    mixed = os.path.join(TMP, f"{key}-mix.m4a")
    if music and os.path.exists(music):
        off = music_offset(music, total + 0.6)
        afc = (f"[1:a]atrim={off:.2f},asetpts=PTS-STARTPTS,"
               f"aloop=loop=-1:size=2e9,atrim=0:{total + 0.6:.3f},"
               f"volume={MUS_VOL},afade=t=in:st=0:d=0.35,"
               f"afade=t=out:st={total - 0.6:.3f}:d=1.0[mus];"
               f"[0:a]asplit[vo1][vosc];"
               f"[mus][vosc]sidechaincompress=threshold={MUS_THRESH}:ratio={MUS_RATIO}:"
               f"attack=8:release=260[duck];"
               f"[vo1][duck]amix=inputs=2:duration=first:normalize=0,"
               f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", audio, "-i", music,
                        "-filter_complex", afc, "-map", "[aout]",
                        "-t", f"{total:.3f}", "-c:a", "aac", "-b:a", "192k",
                        "-ar", "48000", mixed], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", audio,
                        "-af", "aresample=48000", "-t", f"{total:.3f}",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        mixed], check=True)

    # ── ZŁOŻENIE ──────────────────────────────────────────────────────────
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", mixed,
                    "-map", "0:v", "-map", "1:a", "-c", "copy",
                    "-movflags", "+faststart", final], check=True)

    # Kontrola po fakcie: metadane potrafią kłamać, więc porównujemy DŁUGOŚĆ
    # ZDEKODOWANEJ ścieżki z długością obrazu. To jedyny sposób, w jaki ten
    # błąd dawał się zauważyć bez odsłuchu.
    got = _decoded_audio_len(final)
    if abs(got - total) > 0.5:
        raise SystemExit(
            f"{key}: ścieżka dźwiękowa ma {got:.2f} s zamiast {total:.2f} s "
            f"— obraz i dźwięk się rozjadą. Nie kopiuję do final/.")
    return final


def _decoded_audio_len(path):
    """Ile REALNIE trwa dźwięk po zdekodowaniu.

    `ffprobe` czyta długość z metadanych kontenera, a te potrafią być
    poprawne przy uszkodzonej ścieżce. Jedyna wiarygodna miara to
    przepuszczenie audio przez dekoder i policzenie tego, co wyszło.
    """
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-f", "null", "-",
         "-stats_period", "1000"], capture_output=True, text=True)
    del out
    wav = os.path.join(TMP, "declen.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vn",
                    "-ar", "16000", "-ac", "1", wav], check=True)
    return dur(wav)


def brand_pop(st, base, d=0.30):
    u = f"(t-{st:.3f})/{d}"
    return (f"'{base}*if(lt(t,{st:.3f}),0.88,"
            f"if(lt({u},0.6),0.88+0.18*(({u})/0.6),"
            f"if(lt({u},1),1.06-0.06*((({u})-0.6)/0.4),1)))'")


def build_story(key):
    # zabezpieczenie: patrz komentarz przy VO_TEXT["ugc"]
    if VO_TEXT.get(key) is None and key == "ugc":
        pass  # dźwięk pochodzi z ujęcia, nie z TTS — nic nie generujemy
    music = MUSIC
    vo_path = os.path.join(VOICE, f"vo-{key}.mp3")
    if not os.path.exists(vo_path):
        raise SystemExit(f"Brak lektora {vo_path} — wygeneruj go najpierw.")
    cfg = STORIES[key]
    make_brand(key, cfg)
    tl, total = build_timeline(vo_path, cfg["script"])
    print(f"\n— {key} ({total:.2f}s):")
    for s in tl:
        print(f"   {s['start']:5.2f}–{s['end']:5.2f}  {s['shot']:10}  "
              f"{' / '.join(s['lines']) or '(endcard)'}")
    meta = make_line_overlays(tl, key)
    base = build_video(tl, total, key)
    audio = build_audio(vo_path, total, key)
    out = compose(tl, meta, base, audio, total, key,
                  music if os.path.exists(music) else None)
    print(f"== {key}: {out} ({dur(out):.2f}s)"
          + ("  [z muzyką]" if os.path.exists(music) else "  [bez muzyki]"))


if __name__ == "__main__":
    keys = sys.argv[1:] or list(STORIES)
    for k in keys:
        if k not in STORIES:
            raise SystemExit(f"Nieznany scenariusz '{k}'. Dostępne: {', '.join(STORIES)}")
        build_story(k)
