---
name: przejscia-enter-pulapki
description: Pułapki nowych wejść plansz w package.py (swipe/bars/glitch/count/bg) — xPercent belki, dur vs count_dur, master vs edl
metadata:
  type: project
---

Katalog przejść z 12.12 (`ENTER_FX` + `ENTER_LAYERED`, `beat`/`count`, `bg`) to szkic do wyboru MK, poza cyklem `auto`.

- W `count` czas liczenia to `count_dur`. `dur` to długość planszy: wpisany w `dur` licznik nie dobiega do końca.
- Warstwa animowana `xPercent` przesuwa się o procent własnej szerokości, nie kadru. Sprawdź klatkę po wejściu, czy nic nie zostało przy krawędzi.
- Biblioteka klipów podpięta dowiązaniem z innego worktree może mieć master starszy niż edl (package.py stop „master nieaktualny”). Wybierz klip ze zgodnym `recipe.json` albo tnij we własnym build/, nie przez dowiązanie.

**Why:** oba pierwsze błędy przeszły `hyperframes check` na zielono, wyszły dopiero na arkuszu klatek.
**How to apply:** po każdym nowym przejściu zrób arkusz klatek (+0,12/+0,3/+0,5/+2,2 s od startu). ADR: `.ai/decisions/2026-12-12-katalog-przejsc-plansz.md`. Zobacz [[higgsfield-mcp-limity]].

Odcinki 16:9 nie dostają żadnego `enter` z automatu (cykl tylko w pionie). Do 13.12 wszystkie 58 plansz w odcinkach to było przenikanie z błyskiem. Włącznik: `"enters": "auto"` w storyboardzie odcinka (MK 13.12). Opublikowanych odcinków nie przerabiamy, bo YouTube nie podmienia pliku.
