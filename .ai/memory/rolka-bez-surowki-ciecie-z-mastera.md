---
name: rolka-bez-surowki-ciecie-z-mastera
description: Gdy surówki nie ma na dysku, poprawki cięć rolek robimy z mastera biblioteki (master_recut.py) — jak i na co uważać
metadata:
  type: project
---

Folder „nagrywki pazdziernik 2026” (doram.mov, sesja) zniknął z Downloads w grudniu 2026. Poprawki cięć ch-doram-6, ch-offers-1 i ch-marpasz-2 (13–14.12) poszły z mastera biblioteki v1 jako źródła: `~/Youtube Projects/27-11/_robocze/master_recut.py` (kopia mastera w `zrodla/<id>-master-v1.mp4`, klucz źródła `<kod>m` w `tools/sources.py`, wpis w `data/external-clips.json` nadpisuje wpis `clips.json` o tym samym id).

- Transkrybuj dwa razy: bez podpowiedzi i z podpowiedzią wypełniaczy („Eee, yyy, mmm…”). Pierwsza gubi powtórzenia, druga potrafi zmyślić drugie słowo („miesięcznie. Miesięcznie.” było jednym słowem — rozstrzyga RMS).
- Każde cięcie sprawdź testem sklejki: złącz zakresy i przepuść przez Whisper. Przejęzyczenie (np. „zaostrzydziliśmy”) słychać dopiero tam.
- Skrócone pauzy obok cięcia dają dwie sklejki < 0,7 s od siebie i B2 zgłasza G; wtedy `keep_pauses`.
- Pierwsze słowo w 0,00 s po eksporcie dostaje ujemny start i kotwica `at` go nie znajduje — popraw w `fixed_words`.

**Why:** bez surówki jedynym źródłem jest master; Whisper na nim myli się inaczej niż na surówce.
**How to apply:** przy każdej poprawce rolki bez surówki. Zobacz [[whisper-gubi-falstarty]], [[wypelniacz-rozstrzyga-analiza-glosu]].
