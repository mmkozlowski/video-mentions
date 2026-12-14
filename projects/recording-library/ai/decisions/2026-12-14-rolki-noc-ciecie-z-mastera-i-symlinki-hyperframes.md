# Partia nocna rolek: cięcie z mastera biblioteki i media HyperFrames poza projektem

**Data:** 2026-12-14
**Status:** ✅ wdrożone (7 rolek w Studiu, gałąź `mmkozlowski/rolki-anim-partia-noc`)

## Problem

1. Bazy organiczne z reklam (ad-33-g1, ad-11-r1, ad-14-r4) i poprawki ERP lat 90 / ChatGPT trzeba było ciąć
   bez surówki: nagrań źródłowych nie ma już na dysku, zostały tylko mastery biblioteki.
2. Render bazy przez `package.py --render` dawał film **bez dźwięku twarzy**, a miks muzyki padał na braku `[0:a]`.

## Diagnoza

- `package.py` kładzie w `build/packaging/<id>/<fmt>/media/` **symlinki** (face.mp4 → `build/library/<id>/master-x1.05.mp4`,
  logo z `packaging/brand`). `hyperframes@latest` (0.10.42) pomija media, które po rozwiązaniu linku leżą
  „poza projektem w prywatnej lokalizacji”: `Media "face" references media/face.mp4, which is outside the project in a
  private location; it was left out of the render`. Dotyczy worktree w `~/Repo/…/.claude/worktrees/…`; w worktree
  w `~/orca/workspaces/…` render przechodzi. `motion_samples.render_full` kopiuje media, więc --anim tego nie ma.

## Decyzja

- Worktree partii przeniesiony do `~/orca/workspaces/video-mentions/rolki-anim-noc` (zamiast łatać package.py nocą).
- `tools/library_trim.py`: nowy klip z mastera biblioteki (oś mastera, bez drugiego gradingu), words/splices/recipe
  + wpis w `data/external-clips.json`. Sklejki mastera bazowego wewnątrz zakresów też trafiają do `splices.json`.
- Poprawki klipów z `master_recut.py` (ch-offers-1, ch-marpasz-2) przez wrapper podmieniający w pamięci jeden zakres
  i `verified_start` — wspólnego skryptu nie ruszamy, bo równolegle używa go inna sesja. Zakresy i dowody sklejek
  zostają w `data/external-clips.json`.
- Warianty z animacją nazywane `<klip>--anim` (`"variant": "anim"`, nazwa pliku storyboardu = nazwa wariantu),
  inaczej `scorecard` ich nie widzi i `export_studio` nie zakłada wariantu.

## Pułapki

- **Start w środku głoski, która jest cicha:** „zbiera” zaczyna się od tarcia „z” (13,58–13,64 s, −38…−42 dB,
  dużo energii > 3,5 kHz), potem zwarcie „b”. Cięcie w „ciszy” 13,68 zjadło „z” → „biera”. Przy spółgłoskach szczelinowych
  patrz na udział wysokich częstotliwości, nie tylko RMS.
- **Powtórzenia w źródle bywają potrójne** (marpasz: trzy „bardzo” w 0,8 s) — test sklejki Whisperem, nie tylko RMS.
- **`words_in` zostawia słowa nachodzące na granicę cięcia** („a na”, „daje”) — po każdym library_trim przejrzyj
  napisy na sklejkach.
- B2 nie widzi whipów z warstwy --anim: cięcie przykryte whipem dostaje wyjątek z powodem, nie poprawkę.
- `pgrep -f "<wzorzec>"` w pętli czekania łapie samą pętlę (jej linia poleceń zawiera wzorzec) — czekaj na zadanie tła.

Powiązane: [[2026-12-01-klipy-spoza-biblioteki-rolki-27-11]], [[2026-12-01-standard-rolek-ikony-przejscia-zajakniecia]].
