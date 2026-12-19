---
name: whisper-przesuniecie-krawedzi-surowki
description: Na długich surówkach 720p (13.12) czasy słów Whispera są o 0,3–0,5 s za wcześnie — krawędzie cięcia ustawiaj po RMS i teście transkrypcji wycinka
metadata:
  type: project
---

Na nagraniach z 13.12 (odc. 22/23) koniec słowa w transkrypcji Whispera (large-v3-turbo, word timestamps) wypada 0,3–0,5 s
przed rzeczywistym końcem dźwięku. Krawędź „po Whisperze” ucinała końcówki („wymyślać”, „2027 roku.”), a start zostawiał
ogon poprzedniego słowa („tysięcy”, „efekt.”, „przygotować.”).

**Why:** B0.5 (odsłuch sklejek) nie łapie słowa, które miało wypaść, a zostało; B1 łapie dopiero koniec w mowie na renderze.

**How to apply:** granica = dołek RMS (`splice_guard.profile`, < −45 dB) + transkrypcja wycinka źródła kończącego się na
krawędzi (`splice_guard.transcribe`); po `rough_cut.py --master` przejrzyj `words.json` na początkach zakresów z `mapa.json`.
ADR: `.ai/decisions/2026-12-19-odcinki-z-surowki-rough-cut-master.md`. Powiązane: [[baza-bledow-ciecia]].
