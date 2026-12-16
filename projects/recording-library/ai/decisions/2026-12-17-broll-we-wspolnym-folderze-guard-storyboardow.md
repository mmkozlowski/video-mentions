# B-roll spoza gita we wspólnym folderze i strażnik ścieżek storyboardów

**Data:** 2026-12-17
**Status:** ✅ wdrożone

## Problem

Storyboardy wskazują b-roll ścieżkami względnymi do projektu: `assets/broll/hf/video/h01…h18` (Higgsfield, MP4 poza
gitem), `build/broll-real/…` (stock, Veo, Słupsk) i `build/screens/…` (nagrania ekranu odc. 14). Te pliki leżały
tylko w worktree `cerith`, a inne worktree miały do nich symlinki. 16.12 cerith usunięto przy porządkach (ADR vault
`2026-12-16-wideo-jeden-worktree-retencja`). 43 storyboardy z h01–h18 i 27 z `build/broll-real` zostały bez plików.
Żaden test tego nie zauważył, bo ścieżka w JSON-ie to zwykły napis.

## Decyzja

- **h01–h18 odzyskane z historii Higgsfield** do `~/Media/flowbiz-wideo/projects/recording-library/assets/broll/hf/video/`.
- **`media_link.py` obejmuje b-roll spoza gita:** `LINKED` to teraz ścieżki względne do projektu
  (`build/library`, `build/work`, `build/klocki`, `build/broll-real`, `build/screens`, `assets/broll/hf/video`).
  W worktree są symlinkami do wspólnego folderu. Wiszący symlink do usuniętego worktree jest przepinany.
- **`stable_path(src)`** mówi, gdzie naprawdę leży plik ze storyboardu: pod `LINKED` we wspólnym folderze, w
  pozostałych przypadkach w projekcie. `package.py` (`media_source`) bierze plik ze wspólnego folderu, gdy worktree
  nie ma symlinków. Storyboardy zostają przy ścieżkach względnych: stabilność daje wspólny folder, a nie zapisana
  w JSON-ie ścieżka bezwzględna, bo ta zależałaby od maszyny.
- **Strażnik `tools/test_storyboard_media.py`** (w bramce unittest): każda ścieżka mediów w każdym storyboardzie
  ma prowadzić do pliku w gicie albo we wspólnym folderze. Test pada, gdy pliku nie ma, gdy ścieżka bezwzględna
  albo symlink prowadzi do worktree (`~/orca/workspaces`, `~/Repo/video-mentions-<gałąź>`, `.claude/worktrees`),
  i gdy plik jest poza gitem i poza `LINKED`, czyli żyje tylko w jednym worktree.

## Pułapki

- **24 pliki przepadły na dobre:** 14 z `build/broll-real` i 10 z `build/screens`. Nie ma ich nigdzie na dysku,
  zostały tylko wiszące symlinki w `rolki-anim-noc` i `video-mentions-noc-1612`. Są w `KNOWN_LOST` w teście, a ta
  lista może tylko maleć. Storyboardy, które ich używają (reklamy ad-*, ep-doram, ep-rezon, ep-marpasz, o14-*…),
  nie wyrenderują się, dopóki ktoś nie wygeneruje albo nie podmieni tych ujęć.
- Test liczy wspólny folder sam (`~/Media/flowbiz-wideo` albo `STORYBOARD_MEDIA_SHARED`), bez `media_retention.SHARED`,
  bo `test_media_retention` podmienia `STUDIO_SHARED` przed importem. Na maszynie bez wspólnego folderu test jest pomijany.
- `media_retention.PROTECTED_BUILD` ma te same katalogi `build/` co `LINKED`.
