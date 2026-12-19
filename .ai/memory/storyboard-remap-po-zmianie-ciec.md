---
name: storyboard-remap-po-zmianie-ciec
description: Po zmianie cięć mastera odcinka z surówki przelicz liczbowe czasy storyboardu tools/storyboard_remap.py (stara mapa skopiowana PRZED --master); przeliczenie „po kolei” zrzuca plansze na jedną chwilę
metadata:
  type: project
---

Storyboardy odcinków z surówki (ep-ai-22/23) mają czasy w sekundach osi mastera. Każde wycięcie wypełniacza przesuwa
plansze za nim. Przeliczaj `python3 tools/storyboard_remap.py <stara mapa.json> packaging/storyboards/<id>.json` —
starą `build/library/<id>/mapa.json` kopiujesz PRZED `rough_cut.py --master`, bo master ją nadpisuje.

**Why:** 19.12.2026 przeliczenie, które szło po nowej mapie po kolei, zrzuciło 30 plansz ep-ai-22 na 308,9 s
(zakresy źródła nie idą po kolei: zajawka z 49. minuty stoi na początku). Poszło tak do renderu i do B2, bo B2 nie
sprawdza nakładania plansz. Storyboard był poza gitem — odtworzony ze skryptu w transkrypcji sesji.

**How to apply:** po remapie porównaj przesunięcia (mają rosnąć monotonicznie razem z wycięciami); commituj storyboard
od razu po utworzeniu. ADR `.ai/decisions/2026-12-19-odcinki-z-surowki-rough-cut-master.md`, [[whisper-przesuniecie-krawedzi-surowki]].
