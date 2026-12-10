---
name: eksport-studia-z-worktree-kasuje-karty
description: DO 10.12 export_studio.main() budował spis od zera z jednego worktree i kasował cudze karty; od 10.12 scala po karcie/wariancie/formacie, bezpiecznik >10% (kod 3), .bak, auto-eksport wyłączony
metadata:
  type: project
---

**Stan od 10.12.2026:** `export_studio.main()` scala karty worktree z obecnym spisem (karta po `id`, wariant po `id`,
format po `format`); karty znikają tylko przy `--prune` albo gdy Studio je odrzuciło (sekcja „odrzucone”, `removed.json`;
odrzucony wariant bazowy NIE usuwa karty — ma to samo id co karta). Spadek liczby kart o >10% → odmowa zapisu, kod 3
(obejście `--allow-shrink`); przed każdym zapisem `<plik>.bak`; zapis atomowy. Auto-eksport po renderze domyślnie
wyłączony (`STUDIO_AUTO_EXPORT=0`). ADR: `.ai/decisions/2026-12-10-eksport-studia-scala-spis.md`.

Historia (do 10.12): `export_studio.main()` (też automatycznie po `package.py --render`) zapisywał `studio-manifest-v2.json` wyłącznie
z plików w `final/samples` worktree, z którego go uruchomiono. Worktree `rolki-top10-2711` miał 0 ze 110 plików
z bieżącego spisu (61 kart) — eksport stamtąd zostawiłby w Studiu tylko nowe rolki. Ślady wcześniejszych wpadek:
`studio-manifest-v2.json.bak-2026-12-03-1236-nadpisany`, `…-wyczyszczony`.

**Why:** spis jest jeden dla wszystkich gałęzi (~/Media/flowbiz-wideo); 10.12 render szkiców z worktree zbił go z 81 do 36
kart (monti przywrócił z .bak) — dlatego scalanie i bezpiecznik zamiast dyscypliny.

**How to apply:** pojedyncze filmy → `studio_publish.py` (bramki); renderów całego worktree → `export_studio.py`
(scala). Odmowa z kodem 3 = sprawdź, skąd spadek, zanim dasz `--allow-shrink`. Dawny ręczny sposób: backup spisu i indeksu → `export_studio.publish()` + `build_preview()` dla każdego pliku → karty
dopisane do `cards` (zastąpienie po `id`) → grupa dopisana w `studio-index.json`. Tak weszły 4.12.2026 rolki
`r2711-*` (grupa „Sesja 27.11 — rolki 9:16”, 61 → 80 kart). Sprawdzenie: `curl 127.0.0.1:4318/api/videos`.
Powiązane: [[studio-czyta-spis-po-eksporcie]].
