---
name: master-vfr-dryf-osi
description: rough_cut --master z surówki VFR — oś mastera ≠ suma zakresów; sprawdzaj ffprobe vs mapa.json
metadata:
  type: project
---

Master z `rough_cut.py --master` musi mieć oś (ffprobe, obraz i dźwięk) równą sumie zakresów `mapa.json`. Do 19.12 surówki
13.12 (VFR) dawały +3–4 s na ~78 sklejkach i plansze/rozdziały odcinków 22/23 jechały coraz wcześniej niż mowa —
render pokazywał „a/v 0.000 s”, więc nic tego nie zgłaszało. Teraz pilnuje tego `master_drift` w `build_master`
(master nie jest podmieniany przy rozjeździe > 0,1 s).

**Why:** liczba próbek PCM ≠ oś filmu, gdy w dźwięku są przerwy znaczników czasu; narzędzia liczące czas z PCM
(edge_check, words.json) rozjeżdżają się z obrazem po cichu.

**How to apply:** po zmianie sposobu cięcia segmentów sprawdź `ffprobe stream=duration` mastera i sumę `mapa.json`;
końce zakresów są dociągane do pełnych klatek (≤ 1 klatka, cichsza granica), więc po `--master` puść B1 i przelicz
storyboard ([[storyboard-remap-po-zmianie-ciec]]).
