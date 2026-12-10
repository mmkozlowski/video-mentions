# Historia wersji w studio_publish po karcie i formacie, nie po nazwie pliku

**Data:** 2026-12-10
**Status:** ✅ wdrożone (PR draft)

## Problem

ep-bom v2j wyszedł w Studiu jako „v1”, więc uwagi MK do v2j zapisały się z `version: "v1"`. Studio numeruje wersje z listy `versions` formatu w `studio-manifest-v2.json`.

## Diagnoza

`studio_publish.py` ustawiał `versions = ledger[video.stem]`, a rejestr `exports/versions.json` jest kluczowany **nazwą pliku**:
- v1 ep-bom to `ep-bom__youtube-A`/`-AB`, dopisany do spisu ręcznie 07.12 bez wpisu w rejestrze;
- v2j to `ep-bom__youtube-F`.

Nowa nazwa dostała więc nową historię z jednym wpisem. Ta sama klasa błędu wraca przy każdej zmianie sufiksu palety (F → G).

## Decyzja

`format_versions(fmt_entry, ledger_versions, samples_dir)`:
- dotychczasowe `versions` formatu karty zostają;
- dochodzą wpisy rejestru dla nowego pliku (bez duplikatów po `(file, at)`);
- poprzedni plik bez żadnego wpisu (dopisany ręcznie) wchodzi jako wersja z czasem modyfikacji pliku;
- kolejność jak w rejestrze: najnowsza pierwsza.

Rejestr dalej jest kluczowany nazwą pliku, bo czytają go inne narzędzia. Zmienia się tylko to, co trafia do spisu.

## Pułapki

- Pełny eksport (`export_studio.main`) dalej bierze historię z `ledger.get(stem)`. Przebudowa spisu od zera zgubi przeniesioną historię formatu, któremu zmieniła się nazwa pliku. Poprawka tylko w `studio_publish`, zgodnie ze zleceniem.
- Studio ma obejście po swojej stronie (flowbiz-ads-studio PR #18, `unlistedEarlierRenders`): uwagi starsze niż najstarszy render dowodzą zgubionej wersji. Obie poprawki się nie dublują. Gdy spis ma pełną historię, takich uwag nie ma.
- Test: `python3 -m unittest test_studio_publish` z `projects/recording-library/tools/`.
