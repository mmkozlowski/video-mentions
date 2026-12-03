---
name: eksport-studia-z-sumy-wejsc
description: export_studio.py buduje spis Studia WYŁĄCZNIE z lokalnego worktree (final/samples, build/library, raw/, storyboardy) — z niepełnego worktree kasuje karty innych sesji; bezpieczny pełny eksport = suma wejść + próba na kopii
metadata:
  type: project
---

Spis v2 (`studio-manifest-v2.json`) jest NADPISYWANY, nie scalany. Karta trafia do niego tylko, gdy worktree, z którego
puszczasz eksport, ma: plik w **lokalnym** `final/samples/` (nie we wspólnym folderze!), storyboard w
`packaging/storyboards/`, wpis klipu w `data/external-clips.json` / clips i `build/library/<klip>/words.json`.
Czego brak — znika ze Studia. Daty i decyzje zostają (`flowbiz-ads-studio-cmo/data/videos/`), karty nie.

Tak listę wyczyszczono co najmniej dwa razy (02.12 render o14, 03.12 11:33 `…bak-wyczyszczony`). Pułapka jest
w tym, że `package.py --render` i sklejki wołają eksport **automatycznie** — render w świeżym worktree = wipe.
W małych worktree renderuj z `STUDIO_AUTO_EXPORT=0`, a karty dopisuj do spisu ręcznie albo przez pełny eksport niżej.

Pełny eksport bez strat (03.12, wynik identyczny 61/61 kart):
1. świeży `git worktree add --detach <tmp> origin/main`;
2. `cp -c -p` wszystkich `~/Media/flowbiz-wideo/projects/recording-library/final/samples/*.mp4` do `<tmp>/…/final/samples/`
   (mtime zachowany → `publish()` nic nie kopiuje, 0 nowych wersji);
3. `cp -c -R -n` sumy `build/library`, `raw/`, `exports/`, `assets/broll/hf/video` z `cerith` + worktree rolek;
4. niezmergowane storyboardy/klipy innych gałęzi i niezacommitowane z `cerith` — skopiuj do `<tmp>`, NIE commituj
   (uwaga: `git apply -3` STAGE'uje pliki — wpadło tak na main 0c1f316, cofnięte 4c76ec0);
5. próba: `STUDIO_SHARED=<kopia cp -c -R ~/Media/flowbiz-wideo> python3 tools/export_studio.py`, porównaj id kart,
   warianty, pliki i grupy z obecnym spisem; na żywo dopiero przy zerowej różnicy, z `.bak-<data>` spisów.

Nowa seria rolek = prefiks w `SERIES` (`scorecard.py`), inaczej grupa „Reklamy z promptera (8.10)”.
Powiązane: [[studio-czyta-spis-po-eksporcie]].

**03.12 po scaleniu:** wszystkie gałęzie z rolkami i storyboardy z `cerith` są na main (b8eff51) — pełny eksport
z samego main + filmy i `build/`/`raw/` (kroki 1–3, 5) daje 61/61 kart; krok 4 tylko dla pracy spoza main.
