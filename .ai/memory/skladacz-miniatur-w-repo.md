---
name: skladacz-miniatur-w-repo
description: składacz miniatur to tools/thumbnail_compose.py; ~/Youtube Projects/_miniatury/compose_v3.py to wrapper importujący go z ~/Repo/video-mentions — po zmianie składacza zrób pull w głównym folderze
metadata:
  type: project
---

Od 17.12.2026 miniatury YT składa `projects/recording-library/tools/thumbnail_compose.py specs.json`. Zasoby (krój, logo, tła, `cut-*.png`) zostają w `~/Youtube Projects/_miniatury` (`$THUMB_ASSETS`). Stary `compose_v3.py` w tym katalogu to cienki wrapper: importuje moduł z **głównego checkoutu** `~/Repo/video-mentions` (`$VIDEO_MENTIONS_REPO`), oryginał leży obok jako `compose_v3.py.bak-2026-12-17`. Hasło w `words` łamie się samo w 2 linie, gdy w jednej litery („H” w kroju) < 12% kadru (M4); miara zgadza się z pomiarem weryfikatora (F VacuActiv: 87 vs 88 px).

**Why:** zgoda #20 — dłuższe hasła oblewały M4, a szkic dwóch linii żył w `/tmp`.
**How to apply:** po pushu zmiany w składaczu zrób `git -C ~/Repo/video-mentions pull --ff-only`, inaczej wrapper uruchomi starą wersję. Testy: `test_thumbnail_compose.py` (render pomijany bez kroju). ADR: [[2026-12-16-weryfikator-okladek]] (aktualizacja 17.12). Powiązane: [[bramka-miniatur-thumb-check]].
