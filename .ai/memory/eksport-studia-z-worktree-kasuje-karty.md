---
name: eksport-studia-z-worktree-kasuje-karty
description: export_studio.main() buduje spis Studia od zera z final/samples JEDNEGO worktree — odpalony z worktree bez cudzych renderów kasuje ich karty; nowe filmy dopisuj do spisu, nie przebudowuj go
metadata:
  type: project
---

`export_studio.main()` (też automatycznie po `package.py --render`) zapisuje `studio-manifest-v2.json` wyłącznie
z plików w `final/samples` worktree, z którego go uruchomiono. Worktree `rolki-top10-2711` miał 0 ze 110 plików
z bieżącego spisu (61 kart) — eksport stamtąd zostawiłby w Studiu tylko nowe rolki. Ślady wcześniejszych wpadek:
`studio-manifest-v2.json.bak-2026-12-03-1236-nadpisany`, `…-wyczyszczony`.

**Why:** spis jest jeden dla wszystkich gałęzi (~/Media/flowbiz-wideo), a eksport nie scala, tylko nadpisuje.

**How to apply:** w worktree z częścią renderów renderuj z `STUDIO_AUTO_EXPORT=0`, a do Studia dopisz karty skryptem
scalającym: backup spisu i indeksu → `export_studio.publish()` + `build_preview()` dla każdego pliku → karty
dopisane do `cards` (zastąpienie po `id`) → grupa dopisana w `studio-index.json`. Tak weszły 4.12.2026 rolki
`r2711-*` (grupa „Sesja 27.11 — rolki 9:16”, 61 → 80 kart). Sprawdzenie: `curl 127.0.0.1:4318/api/videos`.
Powiązane: [[studio-czyta-spis-po-eksporcie]].
