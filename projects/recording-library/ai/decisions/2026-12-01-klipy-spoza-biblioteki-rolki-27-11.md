# Klipy spoza biblioteki: rolki z nagrań 27.11 przez package.py

**Data:** 2026-12-01
**Status:** ✅ wdrożone

## Problem

TOP 10 rolek z sesji 27/29.11 powstało poza biblioteką (`~/Youtube Projects/27-11/_robocze/render_pion.py`):
pion pełnoekranowy, napisy, plakat, bez wstawek i muzyki. MK 01.12: „brakuje animacji wstawek i muzyki…
zrób to zgodnie z wytycznymi do rolki”. Wytyczne realizuje `package.py`, ale ono zna tylko klipy z `edl.py`
i surówki z `sources.py`.

## Decyzja

- **Eksport zamiast przenoszenia cięć do `edl.py`.** Cięcia, poprawki napisów i `end_fix` zostają w `render_pion.py`.
  `export_library_clips.py` (tamże) produkuje `build/library/<id>/` w formacie biblioteki: master 16:9 wykadrowany
  na twarz (kolor „średni” z wytycznych, dźwięk EQ + kompresja + stałe wzmocnienie do −14 LUFS), `words.json`,
  `splices.json`. Wpisy klipów trafiają do `data/external-clips.json`, a `load_clips()` czyta ten plik obok
  `compilations.json`. Źródło `r2711` ma `FACE_CENTER_X = 640`, bo twarz jest już na środku mastera.
- **Storyboardy** `packaging/storyboards/r2711-*.json`: plakat, temat, 3–4 karty na słowach.
- **`captions_over_topic`** (flaga storyboardu): karta tematu wisi kilkanaście sekund i zawsze dzieli z mową
  jakieś słowo, więc `caption_blocks` chował napisy na cały ten czas. Z flagą karta tematu nie blokuje
  napisów. Karty, które naprawdę powtarzają wypowiedź (lista, tytuł), nadal je chowają (wytyczne §8).
  Bez flagi zachowanie się nie zmienia.
- **Lista 4 punktów w pionie = `dense`** (mniejsze odstępy i kółko numeru, tekst bez zmian). Panel ma 500 px
  (dolna strefa zakazana), a 4. wiersz był obcinany. Dotyczy każdego storyboardu z listą ≥ 4 punktów.
- **`cta.youtube`** nadpisuje dolny wiersz planszy rolki („Całe case study na kanale YouTube” → „Więcej na kanale
  YouTube” dla rolek bez pełnego case study).

- **Wersja 3 (01.12, MK: „więcej ekranów na całą stronę… pokaż Telegram… nie tylko moja twarz”):** nowe makiety
  z treścią ze storyboardu w `tools/mockups_reels.py` (`task_pile`, `ai_chat`, `dictation`, `steps`, `om_field`, `pile_grid`),
  `telegram` przyjmuje własne `messages` i `chat`, a w pionie rysuje telefon na prawie cały ekran (`tgx-big`). Rolki r2711
  mają 40–72% czasu na ekranach pełnych. Zmiany wyglądu w makietach przez `tl.set`, nie `tl.call` (render przewija oś czasu).

## Pułapki

- `build/` jest poza gitem, więc master odtwarzasz eksportem: `python3 export_library_clips.py <recording-library> [KOD…]`.
- Kotwice słów po `FIX_SEQ`: „Vibe coding” to jeden token, a `norm()` daje `vibecoding`.
- Ponowny render innych filmów z listą 4 punktów zmieni im wygląd listy. Zmiana jest zamierzona, bo wcześniej 4. punkt był ucięty.
