---
name: media-jedna-kopia-retencja
description: build/library NIE jest odtwarzalny (surówek doram/vacuactiv/sesji października już nie ma) — jedyna kopia w ~/Media/flowbiz-wideo/projects/<p>/build, worktree linkują (media_link.py); retencja media_retention.py, wersje max 2, finały do YT w masters/
metadata:
  type: project
---

Od 16.12.2026 (MK: „jeden worktree, jedne kopie, nie trzymamy wersji trzy dalej”):

- **`build/library` to JEDYNA kopia klipów.** `.gitignore` i `sources.py` mówią „odtwarzalne z surówki”, ale `doram.mov`,
  `vacuactiv.mov` i `~/Downloads/nagrywki pazdziernik 2026` już nie istnieją. Nie kasuj biblioteki, nawet „bo to build/”.
- **Jedna kopia:** `build/library` i `build/work` leżą w `~/Media/flowbiz-wideo/projects/<projekt>/build/`, a worktree mają
  symlinki. W nowym worktree zacznij od `python3 tools/media_link.py --apply`, a sprawdzisz to przez `--check`.
- **Wersje:** `studio_publish`/`export_studio.publish()` przycina `versions/<film>` do 2, a opublikowany odcinek do 1 (retencja).
  Nie nadawaj plikom nazw `-v2`, `_stare-…`. Render nadpisuje, archiwizuje publikacja.
- **Finał do YouTube** `*-1440p-publikacja.mp4` → `~/Media/flowbiz-wideo/projects/<p>/masters/`, nie w worktree.
- **Retencja:** `tools/media_retention.py` (podgląd) / `--apply`; launchd `pl.flowbiz.video-retention` (nd 04:30, z origin/main,
  bez `--raw`, żeby nie dotykać `~/Downloads` z launchd). Log: `~/Media/flowbiz-wideo/retention-log.jsonl`.
- **B-roll spoza gita też we wspólnym (17.12):** `assets/broll/hf/video` (h01–h18), `build/broll-real`, `build/screens`
  są w `media_link.LINKED`. Nowy katalog mediów, na który wskazuje storyboard, dopisz do `LINKED`, bo inaczej
  `test_storyboard_media.py` padnie (plik tylko w worktree = zginie z worktree). 24 pliki broll-real/screens przepadły
  z cerith (`KNOWN_LOST`). ADR `projects/recording-library/ai/decisions/2026-12-17-broll-we-wspolnym-folderze-guard-storyboardow.md`.
- **Bilans miejsca licz z `df`.** Kopie są klonami APFS (`cp -c`), więc usunięcie jednej z dwóch nic nie zwalnia.

**Why:** 16.12 dysk miał 26 GB wolnego. Każdy worktree trzymał własne build/final (cerith 73 GB), a odcinki po 17 wersji.
**How to apply:** ADR vault `ai/decisions/2026-12-16-wideo-jeden-worktree-retencja.md`; skill `montaz-wideo` §„Pliki”.
Powiązane: [[studio-czyta-spis-po-eksporcie]], [[render-studio-czyta-z-worktree]].
