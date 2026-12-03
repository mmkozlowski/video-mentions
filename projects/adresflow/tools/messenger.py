#!/usr/bin/env python3
"""Hooki messengerowe — rozmowa na telefonie jako otwarcie spotu.

Po co to jest: zmierzone otwarcia (patrz `.ai/memory/copy-i-hook.md`) mówią, że
ból odbiorcy bije opis produktu, a RUCH w pierwszej sekundzie bije treść.
Rozmowa na telefonie daje oba naraz — widz czyta cudzą wiadomość (ból) i widzi
pulsujące kropki „pisze…" już w klatce zero (ruch).

Dlaczego generator, a nie ręcznie pisany HTML: wariantów hooka chcemy testować
kilkanaście, a każdy różni się WYŁĄCZNIE tekstem. Trzymanie ich w słowniku
`CHATS` sprawia, że nowy wariant kosztuje trzy linijki i zero kredytów —
tak samo jak `VERSIONS` w `brand.py` i `STORIES` w `story.py`.

    python3 tools/messenger.py                # wypisz warianty
    python3 tools/messenger.py wa-oferta      # wygeneruj HTML jednego wariantu
    python3 tools/messenger.py --all          # wygeneruj + wyrenderuj wszystkie

UWAGA — to jest INSCENIZACJA, nie zrzut prawdziwej rozmowy. Nie ma tu nazwiska,
nazwy komunikatora ani niczego, co czyta się jak opinia konkretnego klienta;
gdyby doszło, przestaje to być dramatyzacja, a staje się fałszywą referencją.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROJ = os.path.join(ROOT, "screens", "messenger")
OUT = os.path.join(ROOT, "build", "screens")

# Wariant hooka. Każdy: nagłówek rozmowy + wiadomości + plansza-pointa.
#
# `msgs` to lista (kto, tekst, godzina):
#   "in"    — rozmówca (biała chmurka po lewej)
#   "out"   — agent    (zielona chmurka po prawej)
#   "typ-in" / "typ-out" — wskaźnik „pisze…", bez tekstu
#
# Zasada doboru treści: OSTATNIA wiadomość rozmówcy ma boleć, a plansza ma
# nazwać koszt, nie produkt. O cenie AdresFlow nie mówimy (decyzja właściciela).
CHATS = {
    # 1. Klient czeka na ogłoszenie — najczystszy ból „czasu do rynku".
    "wa-oferta": {
        "name": "Klient — Piękna 12",
        "status": "online",
        "msgs": [
            ("in",  "Kiedy będzie ogłoszenie na stronach z moim mieszkaniem? Śpieszy mi się.", "9:41"),
            ("typ-out", "", ""),
            ("out", "Potrzebuję 2–3 dni na zdjęcia i opis.", "9:41"),
            ("typ-in", "", ""),
            ("in",  "2–3 dni? To ja popytam gdzie indziej.", "9:42"),
        ],
        "punch": ["OFERTA NIE PRZEPADA", "PRZEZ CENĘ."],
        "punch_accent": 1,
        "kicker": "Przepada przez czekanie.",
    },
    # 1a. Ten sam ból, ale otwarty POWIADOMIENIEM. Widz najpierw widzi baner
    #     na przygaszonym ekranie — dokładnie to, co widzi u siebie dziesięć razy
    #     dziennie — i dopiero potem rozmowa się otwiera.
    "wa-notif": {
        "name": "Klient — Piękna 12",
        "status": "online",
        "notif": {"app": "Wiadomości", "who": "Klient — Piękna 12",
                  "body": "Kiedy będzie ogłoszenie na stronach z moim mieszkaniem? Śpieszy mi się."},
        "msgs": [
            ("in",  "Kiedy będzie ogłoszenie na stronach z moim mieszkaniem? Śpieszy mi się.", "9:41"),
            ("typ-out", "", ""),
            ("out", "Potrzebuję 2–3 dni na zdjęcia i opis.", "9:41"),
            ("typ-in", "", ""),
            ("in",  "2–3 dni? To ja popytam gdzie indziej.", "9:42"),
        ],
        "punch": ["OFERTA NIE PRZEPADA", "PRZEZ CENĘ."],
        "punch_accent": 1,
        "kicker": "Przepada przez czekanie.",
    },
    # 1b. Pytanie o wycenę — najczęstszy pierwszy kontakt, na który agent nie ma
    #     szybkiej odpowiedzi. Miasto celowo Katowice, nie Słupsk: adres
    #     „ul. Piękna 12, Katowice" jest na WSZYSTKICH ekranach produktu
    #     (kw, wycena, oferta), a widz ogląda spoty jeden po drugim.
    "wa-wycena": {
        "name": "Klient — Piękna 12",
        "status": "online",
        "msgs": [
            ("in",  "Dzień dobry, na ile możemy wycenić mieszkanie 3-pokojowe w Katowicach?", "11:04"),
            ("typ-out", "", ""),
            ("out", "Muszę sprawdzić podobne oferty. Odezwę się jutro.", "11:06"),
            ("typ-in", "", ""),
            ("in",  "Jutro? Sąsiad dostał wycenę od ręki.", "11:07"),
        ],
        "punch": ["NIE ZGADUJESZ.", "SPRAWDZASZ."],
        "punch_accent": 1,
        "kicker": "Ceny z aktów notarialnych, nie z ogłoszeń.",
    },
    # 2. Agent do agenta — ból kosztu i terminu u grafika.
    "wa-grafik": {
        "name": "Agnieszka — biuro",
        "status": "online",
        "msgs": [
            ("in",  "Masz kogoś do rzutów 3D? Klient czeka od poniedziałku.", "18:02"),
            ("typ-out", "", ""),
            ("out", "Grafik ma wolny termin dopiero za tydzień.", "18:03"),
            ("typ-in", "", ""),
            ("in",  "Za tydzień klient będzie już u konkurencji.", "18:03"),
        ],
        "punch": ["TYDZIEŃ CZEKANIA", "NA JEDEN RZUT."],
        "punch_accent": 1,
        "kicker": "Tyle kosztuje stara metoda.",
    },
    # 3. Zdjęcia — ból „nie pokażę tego nikomu".
    "wa-zdjecia": {
        "name": "Klient — sprzedający",
        "status": "online",
        "msgs": [
            ("in",  "Widziałem te zdjęcia w ogłoszeniu.", "20:14"),
            ("typ-in", "", ""),
            ("in",  "Mieszkanie wygląda gorzej niż jest. Nie pokażę tego rodzinie.", "20:14"),
            ("typ-out", "", ""),
            ("out", "Umówię fotografa na przyszły tydzień.", "20:15"),
        ],
        "punch": ["ZDJĘCIA SPRZEDAJĄ", "PIERWSZE."],
        "punch_accent": 1,
        "kicker": "Reszta oferty jest druga.",
    },
    # 4. Działka — ból „klient nie widzi tego, co ty".
    "wa-dzialka": {
        "name": "Klient — Sosnowa 4",
        "status": "online",
        "msgs": [
            ("in",  "Byliśmy wczoraj na tej działce.", "12:20"),
            ("typ-in", "", ""),
            ("in",  "Żona mówi, że to tylko trawa. Nie widzi tam domu.", "12:21"),
            ("typ-out", "", ""),
            ("out", "Mogę wysłać wymiary i wypis z planu.", "12:22"),
        ],
        "punch": ["NIKT NIE KUPUJE", "METRÓW."],
        "punch_accent": 1,
        "kicker": "Kupują to, co sobie wyobrażą.",
    },
}

# ── Szablon ──────────────────────────────────────────────────────────────────
# Kadr jest CAŁYM ekranem telefonu, bez obudowy urządzenia. Obudowa zmniejsza
# tekst i czyta się jak reklama; pełny kadr czyta się jak własny ekran widza.

HTML = """<!doctype html>
<html lang="pl" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <title>AdresFlow — hook: {name}</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <link rel="stylesheet" href="assets/app.css" />
    <style>
      /* Jasny motyw komunikatora. Ciemny wyglądałby spójniej z marką, ale
         hook żyje z tego, że widz bierze kadr za własny ekran — a domyślny
         motyw większości telefonów jest jasny. */
      .wa {{
        position: absolute;
        /* 200 px odstępu od góry, a nie 0. Spot dokłada nad kadrem własną parę
           pigułek (eyebrow + znak marki) sięgającą ok. 190 px — bez tej luki
           nagłówek rozmowy i chrome siadały jedno na drugim i oba były
           nieczytelne. Sam hook, puszczany bez lektora, zyskuje przy tym pasek
           tła marki u góry, który czyta się jak ramka telefonu. */
        inset: 200px 0 0 0;
        background: #ece5dd;
        display: flex;
        flex-direction: column;
      }}
      /* Delikatny wzór tła — bez pliku graficznego, żeby projekt nie ciągnął
         assetów, których nie ma w repo. */
      .wa-pattern {{
        position: absolute;
        inset: 0;
        opacity: 0.05;
        background-image:
          radial-gradient(circle at 20% 18%, #0a0b10 3px, transparent 3.5px),
          radial-gradient(circle at 68% 52%, #0a0b10 2px, transparent 2.5px),
          radial-gradient(circle at 42% 84%, #0a0b10 4px, transparent 4.5px);
        background-size: 220px 260px, 180px 200px, 260px 300px;
      }}
      .wa-top {{
        position: relative;
        height: 214px;
        background: #f6f5f3;
        border-bottom: 2px solid rgba(0, 0, 0, 0.08);
        display: flex;
        align-items: flex-end;
        gap: 26px;
        padding: 0 44px 26px 36px;
      }}
      .wa-back {{
        width: 30px;
        height: 52px;
        flex: none;
        margin-bottom: 12px;
      }}
      .wa-back svg {{ display: block; }}
      .wa-av {{
        width: 96px;
        height: 96px;
        border-radius: 999px;
        flex: none;
        /* Ciemniejszy niż w komunikatorze — jasny awatar dawał 2,18:1 na
           pasku #f6f5f3, a bramka wymaga 3:1 dla elementu interfejsu. */
        background: linear-gradient(140deg, #7c8790, #5d6a73);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 40px;
        font-weight: 600;
        color: #ffffff;
      }}
      .wa-who {{ display: flex; flex-direction: column; gap: 6px; min-width: 0; }}
      .wa-name {{
        font-size: 40px;
        font-weight: 600;
        color: #111b21;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }}
      /* #5b6b74 na #f6f5f3 = 4,9:1. Oryginalne #667781 nie przechodzi bramki. */
      .wa-status {{ font-size: 28px; color: #5b6b74; }}

      .wa-body {{
        position: relative;
        flex: 1;
        min-height: 0;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        gap: 28px;
        /* Dolny odstęp 190 px, a nie 34 px: w Reels i TikToku dolne ~15 %
           kadru (od ok. 1632 px) zasłania interfejs aplikacji. Bez tego
           ostatnia — najmocniejsza — wiadomość ląduje pod przyciskami. */
        padding: 40px 36px 190px;
        overflow: hidden;
      }}
      .row {{ display: flex; }}
      .row.in {{ justify-content: flex-start; }}
      .row.out {{ justify-content: flex-end; }}
      .bub {{
        max-width: 800px;
        border-radius: 32px;
        padding: 28px 32px 22px;
        font-size: 40px;
        line-height: 1.32;
        color: #111b21;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);
        position: relative;
      }}
      .row.in .bub {{ background: #ffffff; border-top-left-radius: 10px; }}
      .row.out .bub {{ background: #d9fdd3; border-top-right-radius: 10px; }}
      .meta {{
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 10px;
        margin-top: 12px;
        font-size: 24px;
        color: #3b4a54;   /* ciemniej niż w aplikacji — kontrast na zielonym */
      }}
      .ticks {{ width: 36px; height: 22px; display: block; }}

      /* „pisze…" — trzy kropki. To jedyny element, który rusza się w klatce
         zerowej, więc od niego zależy zmierzony hook_score. */
      .typing {{
        background: #ffffff;
        border-radius: 32px;
        padding: 34px 40px;
        display: flex;
        gap: 16px;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);
      }}
      .row.out .typing {{ background: #d9fdd3; }}
      .dot {{
        width: 22px;
        height: 22px;
        border-radius: 999px;
        background: #7d8b93;
      }}

      .wa-input {{
        position: relative;
        height: 170px;
        background: #f6f5f3;
        border-top: 2px solid rgba(0, 0, 0, 0.08);
        display: flex;
        align-items: center;
        gap: 24px;
        padding: 0 36px;
      }}
      .wa-field {{
        flex: 1;
        height: 104px;
        border-radius: 999px;
        background: #ffffff;
        display: flex;
        align-items: center;
        padding: 0 40px;
        font-size: 34px;
        color: #5b6b74;
      }}
      .wa-send {{
        width: 104px;
        height: 104px;
        border-radius: 999px;
        flex: none;
        background: #00a884;
        display: flex;
        align-items: center;
        justify-content: center;
      }}

      /* ── Powiadomienie ──────────────────────────────────────────────────
         Ekran przygaszony, baner zjeżdża z góry. Przygaszenie zamiast rozmycia,
         bo `filter: blur()` na całym poddrzewie potrafi kosztować kilkanaście
         klatek na sekundę w renderze, a efekt „ekran w stanie spoczynku" daje
         tak samo dobrze. */
      .veil {{
        position: absolute;
        inset: 0;
        background: rgba(8, 9, 13, 0.86);
      }}
      .notif {{
        position: absolute;
        left: 44px;
        right: 44px;
        top: 250px;
        background: rgba(246, 245, 243, 0.97);
        border-radius: 46px;
        padding: 34px 40px;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.55);
      }}
      .notif-top {{
        display: flex;
        align-items: center;
        gap: 18px;
        margin-bottom: 16px;
      }}
      .notif-icon {{
        width: 56px;
        height: 56px;
        border-radius: 16px;
        background: #25d366;
        display: flex;
        align-items: center;
        justify-content: center;
      }}
      .notif-app {{
        font-size: 26px;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #5b6b74;
      }}
      .notif-time {{ margin-left: auto; font-size: 26px; color: #5b6b74; }}
      .notif-who {{ font-size: 38px; font-weight: 600; color: #111b21; }}
      .notif-body {{
        font-size: 36px;
        line-height: 1.3;
        color: #1f2c33;
        margin-top: 8px;
      }}

      /* ── Pointa ─────────────────────────────────────────────────────────
         Rozmowa nie przyciemnia się pod półprzezroczystą warstwą, tylko GAŚNIE
         do zera. Półprzezroczysta plansza wygląda podobnie, ale bramka liczy
         nachodzenie na prostokątach: każda chmurka pod spodem to `text_occluded`
         plus kilka zgłoszeń kontrastu na tekście, którego i tak nikt nie czyta. */
      .punch {{
        position: absolute;
        inset: 0;
        background:
          radial-gradient(900px 700px at 50% 42%, rgba(139, 92, 246, 0.22), transparent 64%),
          var(--bg);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 30px;
        padding: 0 70px;
        opacity: 0;
      }}
      .punch-line {{
        font-size: 96px;
        font-weight: 700;
        letter-spacing: -0.02em;
        line-height: 1.06;
        text-align: center;
        color: var(--text);
      }}
      .punch-line.accent {{
        background: linear-gradient(96deg, var(--accent-hover), var(--magenta));
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
      }}
      .punch-kicker {{
        margin-top: 18px;
        font-size: 40px;
        font-weight: 500;
        color: var(--text-2);
        text-align: center;
      }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="messenger" data-start="0"
         data-duration="{dur}" data-width="1080" data-height="1920" data-fps="30">
      <div class="stage"></div>

      <section id="wa-scene" class="clip" data-start="0" data-duration="{dur}"
               data-track-index="1">
        <div class="wa">
          <div class="wa-pattern"></div>

          <div class="wa-top">
            <div class="wa-back">
              <svg width="30" height="52" viewBox="0 0 30 52" fill="none">
                <path d="M26 4 L6 26 L26 48" stroke="#111b21" stroke-width="5"
                      stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </div>
            <div class="wa-av">{initials}</div>
            <div class="wa-who">
              <div class="wa-name">{name}</div>
              <div class="wa-status">{status}</div>
            </div>
          </div>

          <div class="wa-body">
{rows}
          </div>

          <div class="wa-input">
            <div class="wa-field">Wiadomość</div>
            <div class="wa-send">
              <svg width="46" height="46" viewBox="0 0 24 24" fill="#ffffff">
                <path d="M2.01 21 23 12 2.01 3 2 10l15 2-15 2z" />
              </svg>
            </div>
          </div>
        </div>

{notif_html}
        <div class="punch" id="wa-punch">
{punch_lines}
          <div class="punch-kicker">{kicker}</div>
        </div>
      </section>
    </div>

    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});

{js}

      window.__timelines["messenger"] = tl;
    </script>
  </body>
</html>
"""

TICKS = ('<svg class="ticks" viewBox="0 0 24 14" fill="none">'
         '<path d="M1 7.5 5 11.5 12.5 3" stroke="#53bdeb" stroke-width="2"'
         ' stroke-linecap="round" stroke-linejoin="round"/>'
         '<path d="M8 7.5 12 11.5 19.5 3" stroke="#53bdeb" stroke-width="2"'
         ' stroke-linecap="round" stroke-linejoin="round"/></svg>')

# Rytm rozmowy. Wiadomość, którą widz ma PRZECZYTAĆ, potrzebuje ok. 1,5 s;
# wskaźnik „pisze…" krócej, bo nie niesie treści — ma tylko budować napięcie.
T_FIRST = 0.0    # pierwsza wiadomość jest w kadrze od zera (ruch = kropki)
# Tempo rozmowy ROZLUŹNIONE (2026-09-03) po odbiorze: przy 1,35 s na wiadomość
# hook trzeba było potem ściskać w montażu, a rozmowa jest jedynym ujęciem,
# które widz CZYTA — nie da się jej przewinąć jak transformacji. Przy 1,85 s
# sama rozmowa trwa 6,85 s i wchodzi do spotu w tempie naturalnym.
T_MSG = 1.85     # odstęp po wiadomości z tekstem
T_TYP = 1.10     # odstęp po wskaźniku „pisze…"
T_PUNCH = 0.95   # od ostatniej wiadomości do planszy
# Faza powiadomienia doklejana PRZED rozmową (tylko warianty z kluczem `notif`).
# 2,6 s to tyle, ile trzeba, żeby przeczytać baner i zdążyć poczuć, że to własny
# telefon — krócej czyta się jak błysk, dłużej jak martwy kadr.
T_NOTIF = 2.60
T_TAIL = 1.95    # ile plansza zostaje w kadrze


def initials(name):
    """Dwie litery do awatara — z pierwszego słowa przed myślnikiem."""
    head = name.split("—")[0].strip()
    parts = [p for p in head.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def build(key):
    cfg = CHATS[key]
    msgs = cfg["msgs"]
    notif = cfg.get("notif")

    # ── rozkład czasu ────────────────────────────────────────────────────────
    # Liczymy najpierw, bo `data-duration` musi znać sumę, zanim powstanie HTML.
    times, t = [], T_FIRST + (T_NOTIF if notif else 0.0)
    for kind, _, _ in msgs:
        times.append(t)
        t += T_TYP if kind.startswith("typ") else T_MSG
    t_punch = times[-1] + T_PUNCH
    dur = round(t_punch + T_TAIL, 2)

    rows, js = [], []

    # Pierwsza wiadomość jest widoczna od klatki zerowej — bez niej widz przez
    # pierwsze pół sekundy patrzy na pusty komunikator i hook przepada.
    for i, (kind, text, hour) in enumerate(msgs):
        side = "out" if kind.endswith("out") else "in"
        eid = f"wa-m{i}"
        if kind.startswith("typ"):
            rows.append(
                f'            <div class="row {side}" id="{eid}">\n'
                f'              <div class="typing">\n'
                f'                <div class="dot" id="{eid}-d0"></div>\n'
                f'                <div class="dot" id="{eid}-d1"></div>\n'
                f'                <div class="dot" id="{eid}-d2"></div>\n'
                f'              </div>\n'
                f'            </div>')
        else:
            ticks = TICKS if side == "out" else ""
            rows.append(
                f'            <div class="row {side}" id="{eid}">\n'
                f'              <div class="bub">{text}\n'
                f'                <div class="meta">{hour}{ticks}</div>\n'
                f'              </div>\n'
                f'            </div>')

        at = times[i]
        if at <= (T_NOTIF if notif else 0.0) + 0.001 and not notif:
            # Widoczna od startu: tylko ustawiamy stan, bez animacji wejścia.
            js.append(f'      tl.set("#{eid}", {{ opacity: 1, y: 0, scale: 1 }}, 0);')
        else:
            js.append(
                f'      tl.fromTo("#{eid}", {{ opacity: 0, y: 46, scale: 0.94 }},\n'
                f'        {{ opacity: 1, y: 0, scale: 1, duration: 0.34,\n'
                f'          ease: "back.out(1.7)" }}, {at:.2f});')

        if kind.startswith("typ"):
            # Kropki pulsują przez cały czas życia wskaźnika. Liczba powtórzeń
            # MUSI być skończona — `repeat: -1` łamie determinizm renderu.
            span = (times[i + 1] if i + 1 < len(times) else t_punch) - at
            reps = max(1, int(span / 0.52)) * 2
            for d in range(3):
                js.append(
                    f'      tl.to("#{eid}-d{d}", {{ y: -14, duration: 0.26,\n'
                    f'        repeat: {reps}, yoyo: true, ease: "sine.inOut" }},'
                    f' {at + d * 0.13:.2f});')
            # Wskaźnik znika w chwili, gdy pojawia się wiadomość, którą „pisał".
            if i + 1 < len(times):
                js.append(
                    f'      tl.to("#{eid}", {{ opacity: 0, scale: 0.9, duration: 0.16 }},'
                    f' {times[i + 1] - 0.06:.2f});')

    # ── powiadomienie ────────────────────────────────────────────────────────
    notif_html = ""
    if notif:
        notif_html = (
            '        <div class="veil" id="wa-veil"></div>\n'
            '        <div class="notif" id="wa-notif">\n'
            '          <div class="notif-top">\n'
            '            <div class="notif-icon">\n'
            '              <svg width="30" height="30" viewBox="0 0 24 24" fill="#ffffff">\n'
            '                <path d="M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2z"/>\n'
            '              </svg>\n'
            '            </div>\n'
            f'            <div class="notif-app">{notif["app"]}</div>\n'
            '            <div class="notif-time">teraz</div>\n'
            '          </div>\n'
            f'          <div class="notif-who">{notif["who"]}</div>\n'
            f'          <div class="notif-body">{notif["body"]}</div>\n'
            '        </div>')
        # Baner zjeżdża z góry i odjeżdża, gdy rozmowa się otwiera. Przygaszenie
        # gaśnie ułamek sekundy PÓŹNIEJ niż baner — inaczej czat rozjaśnia się
        # zanim powiadomienie zniknie i przez moment widać oba naraz.
        # Czat jest w fazie powiadomienia WYGASZONY, nie tylko przyciemniony.
        # Bramka liczy nachodzenie na prostokątach i nie wie, że warstwa nad
        # spodem jest nieprzezroczysta — każda chmurka pod spodem to
        # `text_occluded`. Wizualnie wychodzi na to samo: baner na ciemnym
        # ekranie czyta się jak powiadomienie na wygaszonym telefonie.
        js.append('      tl.set("#wa-veil", { opacity: 1 }, 0);')
        js.append('      tl.set(".wa", { opacity: 0 }, 0);')
        js.append(f'      tl.to(".wa", {{ opacity: 1, duration: 0.34,\n'
                  f'        ease: "power2.out" }}, {T_NOTIF - 0.24:.2f});')
        js.append('      tl.fromTo("#wa-notif", { opacity: 0, y: -90 },\n'
                  '        { opacity: 1, y: 0, duration: 0.42, ease: "back.out(1.4)" }, 0.18);')
        js.append(f'      tl.to("#wa-notif", {{ opacity: 0, y: -70, duration: 0.30,\n'
                  f'        ease: "power2.in" }}, {T_NOTIF - 0.42:.2f});')
        js.append(f'      tl.to("#wa-veil", {{ opacity: 0, duration: 0.34,\n'
                  f'        ease: "power2.out" }}, {T_NOTIF - 0.24:.2f});')
    else:
        js.append('      tl.set("#wa-punch", { opacity: 0 }, 0);')

    # ── plansza-pointa ───────────────────────────────────────────────────────
    punch_lines = []
    for i, line in enumerate(cfg["punch"]):
        cls = "punch-line accent" if i == cfg["punch_accent"] else "punch-line"
        punch_lines.append(f'          <div class="{cls}" id="wa-p{i}">{line}</div>')

    js.append(f'      tl.to("#wa-punch", {{ opacity: 1, duration: 0.30,\n'
              f'        ease: "power2.out" }}, {t_punch:.2f});')
    # Czat gaśnie równolegle — patrz komentarz przy `.punch`.
    js.append(f'      tl.to(".wa", {{ opacity: 0, duration: 0.26,\n'
              f'        ease: "power2.out" }}, {t_punch + 0.04:.2f});')
    for i in range(len(cfg["punch"])):
        js.append(
            f'      tl.fromTo("#wa-p{i}", {{ opacity: 0, y: 34 }},\n'
            f'        {{ opacity: 1, y: 0, duration: 0.36, ease: "power3.out" }},'
            f' {t_punch + 0.10 + i * 0.16:.2f});')
    js.append(
        f'      tl.fromTo(".punch-kicker", {{ opacity: 0 }},\n'
        f'        {{ opacity: 1, duration: 0.34 }},'
        f' {t_punch + 0.14 + len(cfg["punch"]) * 0.16:.2f});')

    html = HTML.format(
        name=cfg["name"], status=cfg["status"], initials=initials(cfg["name"]),
        dur=dur, rows="\n".join(rows), punch_lines="\n".join(punch_lines),
        kicker=cfg["kicker"], js="\n".join(js), notif_html=notif_html)

    os.makedirs(PROJ, exist_ok=True)
    with open(os.path.join(PROJ, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return dur, t_punch


def render(key, punch_at=None):
    """check → render → wersja bez planszy-pointy.

    Powstają DWA pliki, bo hook ma dwa zastosowania i różną długość docelową:

    `screen-<key>.mp4` — cała rozmowa razem z planszą. To jest samodzielny
    hook do puszczenia bez lektora.

    `screen-<key>-chat.mp4` — sama rozmowa, ucięta przed planszą. Tego używa
    `story.py` jako UJĘCIA. Plansza w środku spotu byłaby drugą warstwą
    tekstu obok napisów lektora, a poza tym `build_video()` dopasowuje ujęcie
    do przypisanych mu fraz: przy pełnych 7,2 s wychodziło ściśnięcie 2,8x
    i wiadomości przelatywały nieczytelnie (README ostrzega przy 2x).
    """
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(["npx", "--yes", "hyperframes@0.7.85", "check", "messenger"],
                   cwd=os.path.join(ROOT, "screens"), check=True)
    full = os.path.join(OUT, f"screen-{key}.mp4")
    subprocess.run(
        ["npx", "--yes", "hyperframes@0.7.85", "render", "messenger", "--fps", "30",
         "--quality", "high", "--output", full],
        cwd=os.path.join(ROOT, "screens"), check=True)
    if punch_at:
        chat = os.path.join(OUT, f"screen-{key}-chat.mp4")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", full, "-t", f"{punch_at:.3f}",
             "-c:v", "libx264", "-crf", "18", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-r", "30", "-fps_mode", "cfr", "-an",
             chat], check=True)
        # Trzeci plik: ta sama rozmowa ROZMAZANA. Służy jednej frazie —
        # „każdy agent to przeżywa" — czyli momentowi, w którym treść wiadomości
        # przestaje mieć znaczenie, a liczy się sam fakt, że taka wymiana zdań
        # jest wszędzie ta sama. Rozmycie robi jeszcze jedno: zdejmuje z kadru
        # tekst, więc plansza lektora nie musi z nim konkurować o miejsce.
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", chat,
             "-vf", "gblur=sigma=26,eq=brightness=-0.10:saturation=0.92",
             "-c:v", "libx264", "-crf", "20", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-r", "30", "-fps_mode", "cfr", "-an",
             os.path.join(OUT, f"screen-{key}-blur.mp4")], check=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("Warianty hooka:")
        for k, v in CHATS.items():
            print(f"  {k:14s} {' '.join(v['punch'])}")
        raise SystemExit(0)
    keys = list(CHATS) if args[0] == "--all" else args
    for k in keys:
        if k not in CHATS:
            raise SystemExit(f"Nie znam wariantu '{k}'. Dostępne: {', '.join(CHATS)}")
        d, punch_at = build(k)
        print(f"{k}: {d:.2f} s (plansza od {punch_at:.2f} s)"
              f" → screens/messenger/index.html")
        if args[0] == "--all" or "--render" in args:
            render(k, punch_at)
