# Standard rolek: ikony na okładce, różne przejścia, ekrany z katalogu, wycinanie zająknięć

**Data:** 2026-12-01
**Status:** ✅ wdrożone (rolki r2711, TOP 10 wersja 4 i partia 2)

Rozszerza: [[2026-12-01-klipy-spoza-biblioteki-rolki-27-11]].

## Problem

Uwagi MK do TOP 10 (01.12 wieczór): rolki mają być chętniej klikane (ikony narzędzi na okładce), ekrany zmieniają się
zawsze tym samym przenikaniem, lista tekstowa zamiast ekranu, interfejsy „nie jak GPT”, nazwa narzędzia bez jego strony,
Telegram z dwusłownymi dymkami, a w trzech rolkach zostały zająknięcia („ale nie, ale nie”, „krótko, krótko”,
„za za co nie płacisz”, „czyli dyktować… czyli dyktowania”). Do tego kadr A8 (głowa przy krawędzi) i żółty A2.
„To są standardowe wytyczne do wszystkich rolek.”

## Diagnoza zająknięć

Whisper (large-v3-turbo) **nie transkrybuje powtórzeń** — skleja je w jedno rozciągnięte słowo („dyktowania” 2,2 s,
„w” 1,9 s, „płacisz?” 2,1 s). W `words.json` ich nie ma, więc ani cięcie po słowach, ani kontrola transkrypcją gotowego
pliku ich nie łapie. Transkrypcja krótkiego wycinka (pół sekundy–sekunda) już je pokazuje („Ale nie, ale…”).

## Decyzja

- `package.py`: `hook.poster_logos` (kafelki z logo nad etykietą serii, widoczne od klatki 0), `ENTER_FX`/`ENTER_CYCLE`
  — każda plansza dostaje kolejne przejście z cyklu, `enter` w zdarzeniu wymusza konkretne; okładka i plansza końcowa
  zostają przy przenikaniu.
- `mockups_reels.py`: `master_prompt`, `timeline`, `site_scroll`, wariant ChatGPT w `dictation`; `mockups.py`: awatar bota.
- Eksport (`Youtube Projects/27-11/_robocze/export_library_clips.py`): `stutter_scan` (słowo > 0,8 s i > 0,35 s + 0,09 s/znak)
  → weryfikacja: ile w słowie mowy (bez ciszy), transkrypcja wycinka w połówkach, obwiednia RMS → wpis `SRC_CUTS`
  (cięcie w czasie źródła, w dołku sygnału; słowa z cięcia przechodzą za nie). Kadr i kolor per rolka: `CROP_FIX`, `GRADE_FIX`.
- Zasady dla ludzi: `WYTYCZNE-MONTAZU.md` §2 (zająknięcia), §7 (standard rolki), §11 (kontrola); katalog: `KATALOG-UKLADOW.md`.

## Pułapki

- Kotwica na słowo, które cięcie zmieniło („ale” → „ale nie”), wywraca render („nie ma słowa”) — kotwicz na sąsiednie słowo.
- `modules` (strona OM) to cała scena z nagłówkami i montażem 9 modułów — nie nadaje się na 4 s wstawki.
- Zrzut strony w pionie jest nieczytelny bez przybliżenia (`zoom` ~1,7) i nie wolno przewijać poza zrzut (biała pustka).
- GSAP 3 nie ma tweenów `className` — kolory węzłów animuj wprost (`backgroundColor`, `borderColor`).
