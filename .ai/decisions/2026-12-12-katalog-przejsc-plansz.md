# Katalog przejść plansz i akcent na liczbie (szkic do wyboru)

**Data:** 2026-12-12
**Status:** ✅ 13.12 przejścia 01–07 przyjęte jako opcje do odcinków (`"enters": "auto"`); tło 3D odrzucone

## Problem

Brief 3 cmo (vault `marketing/plans/2026-12-12-plan-higgsfield.md`): ciekawsze przejścia między blokami odcinka,
wejścia plansz, akcenty na liczbach. `package.py` miał 6 wejść (`wipe/push/iris/rise/zoom/blinds`) i błysk bieli
na `beat`. Zmiana zakresu tego samego dnia (MK przez orkiestratora): etap = kierunki i jedna próbka, bez produkcji
i bez wydawania kredytów ponad potrzebę.

## Decyzja

- Nowe wejścia w tym samym mechanizmie `enter` (bez skryptu obok): proste z/do w `ENTER_FX` (`doors`, `diagonal`,
  `blur-zoom`) i trzy z własną warstwą nad planszą w `layered_enter()` (`swipe`, `bars`, `glitch`, lista `ENTER_LAYERED`).
  Wejście z warstwą zastępuje błysk bieli na `beat`.
- Akcent na liczbie: `beat` / `count` — licznik od `from` (0) do `to` w pierścieniu SVG, puls na końcu.
  Czas liczenia to `count_dur` (domyślnie 1,3 s), **nie** `dur`, bo `dur` to długość planszy.
- Tło 3D z Higgsfield do każdej planszy: `"bg": "<nazwa>"` → `assets/higgsfield/<nazwa>.png` z powolnym najazdem.
  Pierwsze tło `bg3d-forest-01` (GPT Image 2.6, 1 kr). Z limitu 50 kr wydany 1 kr.
- Nowe wejścia **nie wchodzą do cyklu `auto`**, dopóki MK nie wybierze. Próbka: storyboard
  `ch-offers-1-oferta-5-minut--katalog-przejsc` (16:9, nadtytuł planszy = nazwa przejścia), opis w KATALOG-UKLADOW §2.

## Pułapki

- `swipe`: belka przesuwana `xPercent` liczy procent własnej szerokości (40% kadru). Przy 130% zostawała na prawej
  krawędzi przez całą planszę, więc teraz jedzie od −160% do 280% i startuje od `left:0`.
- `count` z `dur` planszy 4,6 s liczył przez 4,6 s, więc w 2,2 s pokazywał „4 min” zamiast 5. Stąd osobne pole.
- Klip `ch-om-2-excel-wersje` miał w bibliotece starszy master niż edl na gałęzi (różnica 0,05 s), więc próbka
  powstała na klipie, którego master zgadza się z edl. Nie tniemy na nowo przez cudzą bibliotekę podpiętą dowiązaniem.
- Higgsfield MCP w tej sesji oddał wynik normalnie (`jobs_wait` z `result_url`). Błąd schematu z cmo zależy od sesji/klienta,
  nie od konta.

Powiązane: [2026-12-01-standard-rolek-ikony-przejscia-zajakniecia](../projects/recording-library/ai/decisions/2026-12-01-standard-rolek-ikony-przejscia-zajakniecia.md)

## Aktualizacja 13.12 — decyzja MK

MK: „fajne te przejścia i dźwięki, zapisz je jako opcje do wdrożenia do odcinków” oraz o `bg3d-forest-01`:
„chyba zbyt grubo i futurystycznie w tle”.

- Odcinki 16:9 dotąd **nie miały żadnego wejścia** (cykl `auto` działał tylko w pionie; 58 plansz w 8 odcinkach = przenikanie
  + błysk). Nowy przełącznik storyboardu odcinka `"enters": "auto"` → cykl `ENTER_CYCLE_EPISODE`
  (`swipe, doors, bars, diagonal, blur-zoom`). Domyślnie wyłączony: gotowe odcinki renderują się 1:1.
- `count` dostał dźwięk `licznik-3` (wcześniej cisza — brak wpisu w `SFX_FOR`).
- Tło 3D odrzucone; mechanizm `bg` zostaje, nowych teł nie generujemy bez słowa MK.
- **Aktualne odcinki:** 8 odcinków ze storyboardem ma już plik publikacyjny 1440p — YouTube nie podmienia pliku pod tym
  samym filmem, więc ich nie przerabiamy. Przejścia wchodzą od odcinka 14 (ep-bom, w toku) i każdego następnego:
  `"enters": "auto"` + `count` na mocnych liczbach.

## Aktualizacja 13–14.12 — plansze tekstowe

MK o planszy o14-b3 (trzy linie + przekreślenie): „topornie”, prośba o ciekawsze przejścia tekstowe. Nowe style `beat`:
`reveal`, `highlight`, `meter`, `timeline`. Próbki A (reveal + oś czasu + pasek normy) i B (marker zamiast paska)
zaakceptowane 13.12 („fajne przejscia jedno i drugie”); o14-b3 w Studiu ma wariant A.

- **Rozmiar tekstu:** `fit()` zakłada 0,64–0,68 em na znak i przy wąskich literach dawał za mały napis. Nowe style
  używają `fit_tight` (0,56 em na najdłuższe słowo, 0,6 em na linię) i szerokości 900 px w pionie / 1500 px w 16:9.
- **16:9 sprawdzone 14.12** klatkami (`--snapshot`) na kopii storyboardu bez `split` (`split` jest tylko dla pionu,
  a okładka 16:9 wymaga `cover.text`).
- **Dźwięki:** reveal/highlight `whoosh-2` −22 dB, meter `narastanie-1` −20 dB, timeline `pop-1` −20 dB (`SFX_FOR`).

Pułapki: tytuł paska i markera ma `white-space:nowrap` — „Ponad normę” łamał się na dwie linie. Słowo pod markerem
zostaje białe, dopóki marker nie przejedzie (wcześniej znikało na tle markera od wejścia).
