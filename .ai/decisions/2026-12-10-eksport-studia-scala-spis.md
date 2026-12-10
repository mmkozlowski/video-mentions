# Eksport do Studia scala spis, a nie go nadpisuje; auto-eksport tylko jawnie

**Data:** 2026-12-10
**Status:** ✅ wdrożone (PR draft)

## Problem

10.12 monti wyrenderował szkice z worktree przez `package.py --render`. Domyślnie (`STUDIO_AUTO_EXPORT="1"`) to od razu uruchamia `export_studio.main()`, który budował `studio-manifest-v2.json` **od zera** z `final/samples` tego jednego worktree. Spis spadł z 81 kart do 36, a monti przywrócił go z `.bak`. To co najmniej trzecia taka wpadka (02.12, 03.12, 10.12; pamięć `eksport-studia-z-worktree-kasuje-karty`).

## Decyzja

1. **Auto-eksport tylko jawnie.** `STUDIO_AUTO_EXPORT` ma domyślnie `"0"`. Po renderze lub sklejce `package.py` wypisuje, jak wyeksportować:
   - `studio_publish.py <plik>`: wskazane filmy, z bramkami;
   - `export_studio.py`: scalenie wszystkich renderów worktree;
   - albo przy renderze `--export-studio` / `STUDIO_AUTO_EXPORT=1`.
   `assemble_episode.py` i `assemble_short.py` idą tą samą ścieżką (`auto_export()`), ale bez flagi, tylko przez zmienną.
2. **Scalanie po kluczu.** Spis v1 scala filmy po `id`. Spis v2 scala kartę po `id`, w niej wariant po `id`, a w wariancie format po `format`.
   - Worktree z częścią renderów (np. tylko 9:16 wariantu A) podmienia wyłącznie to, co sam ma.
   - Karty spoza worktree znikają tylko przy jawnym `--prune` (stary tryb „od zera”), gdy Studio je odrzuciło (sekcja „odrzucone”, `removed.json`) albo gdy ich pliku nie ma już we wspólnym folderze (sprzątanie, przemianowanie). Inaczej stare wpisy zostawałyby w spisie na zawsze.
   - Read-merge-save obu spisów i indeksu idzie pod blokadą `exports/.export.lock` (`fcntl.flock`). Bez niej dwa równoległe eksporty z różnych worktree nadpisałyby sobie nawzajem nowe karty.
3. **Bezpiecznik.**
   - Gdy po scaleniu zostałoby mniej niż 90% kart obecnego spisu (v1 lub v2), eksport odmawia zapisu i kończy się kodem 3. Obejście daje tylko `--allow-shrink`.
   - Próg jest względny wobec spisu na dysku pomniejszonego o jawne decyzje: odrzucenia w Studiu, `removed.json`, pliki usunięte ze wspólnego folderu. Bezpiecznik łapie więc karty, które giną tylko dlatego, że worktree ich nie ma (`--prune`), a nie blokuje świadomego sprzątania (`studio_cleanup.py`).
   - Uszkodzony spis albo indeks to też odmowa z kodem 3, a nie „pusty spis”. Pierwsza wersja traktowała go jak pusty, a wtedy bezpiecznik nie miał od czego liczyć spadku.
   - Gdy spis się zmniejsza, oprócz `.bak` powstaje kopia `<plik>.bak-<data>-przed-zmniejszeniem`, żeby następny eksport nie nadpisał jedynej kopii.
   - `studio_cleanup.py --tak` najpierw zapisuje spis, a pliki kasuje dopiero po udanym zapisie (kod 0). Wcześniej kasował pliki i ignorował wynik eksportu.
   - Sprawdzenie dzieje się **przed** zapisem obu spisów i indeksu, więc odmowa niczego nie zapisuje. Wyjątek to historia wersji (`versions.json`): pliki są już wtedy we wspólnym folderze.
   - Przed każdym zapisem spisu i indeksu powstaje kopia `<plik>.bak`. Zapis jest atomowy: plik tymczasowy z PID-em, potem `os.replace`.
4. **B4** (`qa/regression/ep-bom-v1.transcript.json` nie istnieje):
   - Pliku nigdy nie było w żadnym commicie. Przypadek dodano w 7562d70 tylko z `segments.json`.
   - ep-bom-v1 oczekuje wyłącznie kategorii A/B, czyli B1 z `segments.json`, a ten wynik daje 8/8.
   - Transkrypcji **nie odtwarzamy**: zmyślona dałaby fałszywą regresję B2/B3. `qa_regression.py` pomija B2 i B3 dla przypadku bez transkrypcji z ostrzeżeniem. Wcześniej B3 wywracał cały przebieg.
   - Gdy przypadek dostanie oczekiwania C–H, trzeba zamrozić prawdziwą transkrypcję z renderu v1.

## Pułapki

- **Dwa poziomy odrzucenia.** Odrzucony **wariant bazowy** ma to samo id co karta. Pierwsza wersja scalania usuwała po nim całą kartę: na kopii spisu zniknęły `ad-28-w1` i `ch-offers-1-oferta-5-minut`, które w Studiu są w sekcjach „przegląd” i „publikujemy”. Odrzucenia karty (sekcja) i wariantu (oznaczenie) trzymamy osobno (`studio_rejections()`). Karta znika dopiero wtedy, gdy wszystkie jej warianty są odrzucone.
- **`export_lines` w worktree bez `raw/`.** `export_lines.main()` wywracał eksport z kodem 1 w każdym worktree bez `raw/` (katalog poza gitem). Teraz kończy się ostrzeżeniem, bo kod wyjścia ma znaczenie (3 = odmowa).
- **Próba na prawdziwych danych.** Pełny `export_studio.py` ze świeżego worktree bez renderów, na kopii `~/Media/flowbiz-wideo`, dał 81 → 81 kart v2, karty identyczne. Przed zmianą ten sam przebieg zapisałby 0 kart. W starym spisie v1 wypadły `o14-s1` i `o14-s3`: wskazywały pliki, których nie ma we wspólnym folderze.
- `assemble_episode.py` i `assemble_short.py` nie mają flagi `--export-studio` (ich argumenty to nazwy klipów), więc eksportują tylko przy `STUDIO_AUTO_EXPORT=1` albo przez `studio_publish.py`. Komunikat to mówi.
- `qa_regression.py` wypisuje w podsumowaniu pominięte bramki, żeby przypadek bez transkrypcji nie wyglądał na pełny przebieg. `--fresh-b3` bez transkrypcji bierze zapisany `review.json`.

Powiązane: pamięć `eksport-studia-z-worktree-kasuje-karty`, `eksport-studia-z-sumy-wejsc`, `studio-czyta-spis-po-eksporcie`; `.ai/decisions/2026-12-10-historia-wersji-po-karcie-i-formacie.md` (studio_publish).
