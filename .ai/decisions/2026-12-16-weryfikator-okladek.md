# Weryfikator okładek: automat (cover_verify.py) + agent na obrazie

**Data:** 2026-12-16
**Status:** ✅ narzędzie i prompt wdrożone; wyzwalacz w rdzeniu: plan, wrzutka okładek rolek do Studia: `studio_publish.py --cover` (16.12 wieczór); miniatury odcinków: jeszcze ręcznie przez produkcję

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
- `studio_publish.py` publikował tylko `.mp4` i odtwarzał `thumb` z klatki, więc nadpisywał podpiętą okładkę. Od 16.12 wieczór: tryb
  `--cover <plik> --card <id>` (tylko `thumb`, poprzednia okładka → `versions/<nazwa okładki>/`, 2 wstecz, sekcja i `publishAt` bez zmian;
  ten sam sha256 = bez zmian), a publikacja `.mp4` zostawia podpiętą `__cover.jpg` jak eksport (`a2d5983`). Nowa wersja rolki
  przy starej okładce = ✗ A6 w weryfikatorze, nie cicha podmiana na klatkę. Miniatury odcinków (`data/episodes/*.json`) poza tym trybem.
- `orca-dzial.sh` nie zna zakładki `cmo-produkcja-wideo`, bo szuka tylko w worktree team. Dlatego jest `cover_verify.py tab`.
- Dopasowanie słów po polsku działa po rdzeniu („kody”/„kodów”, „pól”/„pola”), a liczby także słownie („15”/„piętnaście”).
  Raport podaje, które słowo z nagrania dopasowano, więc agent widzi naciągnięcia.
- Bramka z CLAUDE.md (`python3 -m pytest`) nie działa na tym Macu: brak pytest w każdym pythonie, a `python3` (3.15) nie ma numpy.
  Testy narzędzi przechodzą przez `python3.13 -m unittest discover -s projects/recording-library/tools -p 'test_*.py'`.

Powiązane: [[2026-12-10-bramka-miniatur-thumb-check]], plan wyzwalacza dla rdzenia: `/private/tmp/claude-501/dzialy/cto/okladki/plan-wyzwalacza.md` (do przeniesienia do vaulta).

## Aktualizacja 16.12 wieczór: prawa kolumna w A7 (decyzja cmo)

Hasło okładki rolki kończy się najdalej na x ≤ 950 px na kadrze 1080×1920, więc prawe 130 px zostają wolne. Ta granica nie ma tolerancji, a od następnego przebiegu liczy się jako A7. Pierwszy przebieg 16.12 przepuścił wzór v5 (x ≈ 1040) z uwagą, bo dotyczył wszystkich 12 okładek. Produkcja poprawia wzór i przerabia wszystkie 12.

## Aktualizacja 17.12: A6 rozstrzyga hasło w transkrypcie, nie data (zgoda #20)

**Problem.** 17.12 A6 dał ✗ dla ch-vacu-1 i ch-vacu-2: okładki v6 były starsze od nowego renderu `--anim`, choć cięcie
się nie zmieniło i hasło dalej padało w nagraniu. Sama data mówi tylko, że plik powstał później, a nie, że okładka kłamie.

**Decyzja.** `a6_check` sprawdza, czy hasło okładki pada **jako fraza** w transkrypcie bieżącego pliku rolki (tym samym,
którego używa A3): bez znaczenia wielkość liter, interpunkcja, polskie znaki i odmiana, liczby także słownie, do 3 wtrąconych
słów między słowami hasła, a przy ≥ 4 słowach treści jedno może się nie znaleźć (Whisper pisze „chat” za „czat”).
Rozrzucone po nagraniu słowa nie są frazą — to łapie A3, nie A6. Starsza data zostaje w opisie jako ostrzeżenie
(`evidence.date_warning`). Brak transkryptu albo hasła → dawne porównanie dat z notką. Kod: video-mentions `6f81885`.

**Wynik na przypadkach z 17.12** (te same pliki i transkrypty co raporty 08:31/08:42, bez `--save`, statusy w Studiu bez zmian):
ch-vacu-1 ✓ („przestaje pamiętać moje wytyczne”, bez: czat), ch-vacu-2 ✓ („dane są w głowach na kartkach na mailach”).

W tym samym commicie składacz miniatur przeszedł do repo: `tools/thumbnail_compose.py` (dawny `compose_v3.py`), z łamaniem
hasła w 2 linie, gdy jedna oblewa M4. Pamięć: [[skladacz-miniatur-w-repo]].
