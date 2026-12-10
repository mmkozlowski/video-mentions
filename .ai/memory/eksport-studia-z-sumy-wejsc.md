---
name: eksport-studia-z-sumy-wejsc
description: export_studio.py bierze karty WYŁĄCZNIE z lokalnego worktree; od 10.12 SCALA je ze spisem (nie kasuje cudzych), --prune = stary tryb od zera; przebudowa od zera nadal wymaga sumy wejść + próby na kopii
metadata:
  type: project
---

**Od 10.12.2026 eksport SCALA** (karta → wariant → format po kluczu), więc niepełny worktree już nie kasuje cudzych kart;
bezpiecznik odmawia zapisu (kod 3) przy spadku >10%, przed zapisem `.bak`. Poniższe dotyczy już tylko `--prune`
(spis od zera z tego worktree) — stary tryb, który był domyślny:

Spis v2 (`studio-manifest-v2.json`) był NADPISYWANY, nie scalany. Karta trafiała do niego tylko, gdy worktree, z którego
puszczasz eksport, ma: plik w **lokalnym** `final/samples/` (nie we wspólnym folderze!), storyboard w
`packaging/storyboards/`, wpis klipu w `data/external-clips.json` / clips i `build/library/<klip>/words.json`.
Czego brak — znika ze Studia. Daty i decyzje zostają (`flowbiz-ads-studio-cmo/data/videos/`), karty nie.

Tak listę wyczyszczono co najmniej trzy razy (02.12 render o14, 03.12 11:33 `…bak-wyczyszczony`, 10.12 81 → 36).
Pułapką był **automatyczny** eksport po `package.py --render` i sklejkach — od 10.12 wyłączony domyślnie
(`STUDIO_AUTO_EXPORT=0`), a eksport scala. Pełny eksport niżej potrzebny tylko, gdy celowo przebudowujesz spis (`--prune`).

Pełny eksport bez strat (03.12, wynik identyczny 61/61 kart):
1. świeży `git worktree add --detach <tmp> origin/main`;
2. `cp -c -p` wszystkich `~/Media/flowbiz-wideo/projects/recording-library/final/samples/*.mp4` do `<tmp>/…/final/samples/`
   (mtime zachowany → `publish()` nic nie kopiuje, 0 nowych wersji);
3. `cp -c -R -n` sumy `build/library`, `raw/`, `exports/`, `assets/broll/hf/video` z `cerith` + worktree rolek;
4. niezmergowane storyboardy/klipy innych gałęzi i niezacommitowane z `cerith` — skopiuj do `<tmp>`, NIE commituj
   (uwaga: `git apply -3` STAGE'uje pliki — wpadło tak na main 0c1f316, cofnięte 4c76ec0);
5. próba: `STUDIO_SHARED=<kopia cp -c -R ~/Media/flowbiz-wideo> python3 tools/export_studio.py --prune`, porównaj id kart,
   warianty, pliki i grupy z obecnym spisem; na żywo dopiero przy zerowej różnicy, z `.bak-<data>` spisów.

Nowa seria rolek = prefiks w `SERIES` (`scorecard.py`), inaczej grupa „Reklamy z promptera (8.10)”.
Powiązane: [[studio-czyta-spis-po-eksporcie]].

**03.12 po scaleniu:** wszystkie gałęzie z rolkami i storyboardy z `cerith` są na main (b8eff51) — pełny eksport
z samego main + filmy i `build/`/`raw/` (kroki 1–3, 5) daje 61/61 kart; krok 4 tylko dla pracy spoza main.
