# Kontrola sklejek przed renderem (splice_guard) i jedna runda poprawek odcinka

**Data:** 14.12.2026
**Status:** ✅ wdrożone (`tools/splice_guard.py`, `episode_recut.py --check`, `rough_cut.py --check`, `tools/episode_round.sh`, `tools/episode_remap.py`, `tools/master_words.py`)

## Problem
MK 14.12: „czemu to cały czas nie przechodzi kontroli… gdzie jest wąskie gardło?”. VacuActiv przeszedł 15 rund. Diagnoza:

1. **Kontrola za późno.** Każda poprawka cięcia szła pełnym łańcuchem (recut → Whisper → render 17 min → składanie → B2 → B3), ~35 min, a nocny skrypt nie miał nawet B1. Błąd 1,5 s materiału wychodził po pół godzinie.
2. **Krawędź w dołku między sylabami.** `snap()` brał najcichsze okno 20 ms w ±0,12 s. W v14 trafił w dołek −48 dB wewnątrz „możliwe” (mowa −25 dB) — cięcie zjadło „mo-”, B2: „jest źliwe”. Ta sama klasa co wcześniejsze „glinia|ne”, „zajęła godzi…”.
3. **B3 to ruchomy cel.** Model czyta cały film od nowa i za każdym razem znajduje coś innego w niezmienionych miejscach (teaser, wstawka CTA, „Dziękuję” na końcu, którego w nagraniu nie ma). Każda nowa uwaga = kolejne 35 min.
4. **Osie czasu.** Cięcia z rund w pięciu osiach (v1, v7, v9, v11, v13) i ręczne przeliczanie storyboardu — był już podwójny remap.

## Decyzja
- **`splice_guard.snap_to_silence`**: krawędź tylko w PRAWDZIWEJ ciszy — ciągły odcinek ≥ 40 ms poniżej progu `max(szum + 12 dB, mowa − 30 dB)` z ±3 s otoczenia. Brak ciszy → krawędź bez zmian + ostrzeżenie. Używa go `episode_recut` i `rough_cut` (`--old-snap` tylko do porównań).
- **`--check` przed renderem (~10–15 s, wyniki w pamięci podręcznej po parze krawędzi):**
  - krawędź w mowie (RMS, 30 ms po stronie zostającej) → ostrzeżenie z 10 najgłośniejszymi; w płynnej mowie bywa nieunikniona (79 takich sklejek w VacuActiv przeszło 13 rund odsłuchu);
  - **zgubione słowo = FAIL**: obie strony sklejki transkrybowane osobno (tak brzmią w filmie) i w naturalnym nagraniu; wyrównanie słów; słowo naturalnego nagrania, którego środek leży w części zostającej, a po cięciu go nie słychać → FAIL. Whisper NIE zapisuje urwanej sylaby („źliwe”), tylko pomija całe „nie jest możliwe” — dlatego szukamy brakujących słów, nie dziwnych;
  - wypełniacz przy sklejce, zapętlony Whisper → ostrzeżenie do odsłuchu;
  - wyjątek po odsłuchu: `guard_ok=[(czas, "co słychać naprawdę")]` w planie — powód sprawdzony na źródle, nie zgadnięty.
- **`tools/episode_round.sh <id>`**: krok 0 `--check` zatrzymuje rundę PRZED renderem; potem recut → transkrypcja (`master_words.py`) → `episode_remap.py` (z `remap-stamp.json` przeciw podwójnemu przeliczeniu) → render → składanie → B1 → B2 → B3. Logi w `build/rounds/<id>/`.
- **B3 w kolejnych rundach**: nowa uwaga w miejscu, którego runda nie ruszała, idzie do sprawdzenia na źródle (sekundy), a nie do kolejnej rundy w ciemno. Potwierdzona → poprawka; obalona → `--override` z wynikiem sprawdzenia; niejednoznaczna → lista „do odsłuchu MK”.

## Walidacja
- Znany błąd v14 (824,94→826,50): FAIL „po sklejce nie słychać »możliwe«” + krawędź −41 dB przy progu −57 dB. Poprawka (824,88→826,14): czysto.
- Cały VacuActiv (74 sklejki): 0 FAIL po dwóch wyjątkach sprawdzonych na fali (Whisper „Chagipity”, „to jest” na wyciętym „yyy”).
- Montaż roboczy AI 23: złapany PRAWDZIWY błąd planu — fragment „a na dole napisz…” startował 2670,60 w środku „…te akceptacje” (znaczniki transkrypcji przesunięte o 0,8 s); poprawione na 2671,30.

## Pułapki
- Whisper na 2-sekundowych kawałkach dopowiada końcówki i przesuwa znaczniki o ±0,3 s — porównanie słowo w słowo z transkrypcją źródła dawało 463 alarmy. Decyduje wyrównanie + środek słowa, nie znaczniki.
- Nowy snap zmienia krawędzie cięć bez „!” — pierwsza runda po zmianie przecina wszystkie sklejki od nowa; `--check` sprawdza je wszystkie, zanim ruszy render.

Powiązane: [[2026-12-13-rolki-z-animacjami-wariant-anim]], `qa/cut-errors.jsonl` (ep-vacuactiv-v14-mozliwe), skill `montaz-wideo` §4.
