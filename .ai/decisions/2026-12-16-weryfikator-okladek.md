# Weryfikator okładek: automat (cover_verify.py) + agent na obrazie

**Data:** 2026-12-16
**Status:** ✅ narzędzie i prompt wdrożone; wyzwalacz w rdzeniu: plan, wrzutka do Studia: zablokowana (patrz Pułapki)

## Problem
MK 16.12 (~19:55): okładki mają być sprawdzane według wytycznych i trafiać do Studia bez niego. On widzi tylko te, które dwa razy nie przeszły.
Checklista cmo: vault `marketing/produkcja-wideo/okladki-checklista-weryfikatora.md`.

## Decyzja
- `tools/cover_verify.py` liczy to, co da się zmierzyć, i oddaje JSON `{checks:[{id, ok, detail}], auto_ok, needs_visual}`.
  Odcinek: M1, M2 i M5 z raportu `thumb_check` dla tego samego sha256, M8 i M9. Rolka: A6 i A3. Tekst okładki: C2.
  `ok: null` oznacza, że automat nie rozstrzygnął i decyduje oko. Resztę checklisty ocenia agent (`tools/cover_verifier_prompt.md`).
- Licznik prób prowadzi narzędzie (`record`), nie agent. Stan leży w `~/Media/flowbiz-wideo/cover-verify/state.json`, poza gitem i poza worktree,
  bo weryfikator przychodzi z różnych worktree. Ta sama wersja obrazu z tym samym werdyktem nie liczy się drugi raz.
- Weryfikator tylko czyta. Nie poprawia, nie zmienia sekcji ani `publishAt`, nie uruchamia `thumb_check` na plikach w Studiu i w głównym vaulcie
  (thumb_check zapisuje raport obok obrazu).

## Pułapki
- `/api/videos` Studia nie podaje ścieżek plików, tylko `thumbUrl`. Ścieżki rolek trzeba brać ze spisu v2 we wspólnym folderze.
- Okładka rolki to tylko `thumb` kończący się na `__cover.jpg`. Każdy inny `thumb` to klatka z filmu: kod 3, nie ma czego sprawdzać.
- `studio_publish.py` na main publikuje tylko `.mp4` i odtwarza `thumb` z klatki, więc nadpisuje podpiętą okładkę. Trybu `--cover` jeszcze nie ma,
  a „okładka przeżywa eksport” (`a2d5983`) czeka na gałęzi `narz-wideo-porzadek`. Do tego czasu ✓ dla okładki spoza Studia wraca do produkcji jako „✓ do wrzutki”.
- `orca-dzial.sh` nie zna zakładki `cmo-produkcja-wideo`, bo szuka tylko w worktree team. Dlatego jest `cover_verify.py tab`.
- Dopasowanie słów po polsku działa po rdzeniu („kody”/„kodów”, „pól”/„pola”), a liczby także słownie („15”/„piętnaście”).
  Raport podaje, które słowo z nagrania dopasowano, więc agent widzi naciągnięcia.
- Bramka z CLAUDE.md (`python3 -m pytest`) nie działa na tym Macu: brak pytest w każdym pythonie, a `python3` (3.15) nie ma numpy.
  Testy narzędzi przechodzą przez `python3.13 -m unittest discover -s projects/recording-library/tools -p 'test_*.py'`.

Powiązane: [[2026-12-10-bramka-miniatur-thumb-check]], plan wyzwalacza dla rdzenia: `/private/tmp/claude-501/dzialy/cto/okladki/plan-wyzwalacza.md` (do przeniesienia do vaulta).
