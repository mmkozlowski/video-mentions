---
name: poprawka-slowa-w-bibliotece-rolki
description: Wycięcie słowa z gotowej rolki = tools/library_cut.py (worktree rolki-anim-noc) po odsłuchu splice_guard; pułapki: rozciągnięte słowa Whispera, recipe/segments, wypełniacz bez ciszy
metadata:
  type: project
---

Poprawka jednego słowa w rolce (przejęzyczenie, „bardzo, bardzo”, „eee”, porzucone „z…”) = `python3 tools/library_cut.py <id> od:do --why "…"` na osi `build/library/<id>/master.mp4`. Narzędzie robi kopię `.bak-cut-<czas>`, przelicza words/splices/segments/recipe i wpis w external-clips, usuwa master-x1.05.

Przed cięciem zawsze test: `splice_guard.transcribe(concat(pcm(przed), pcm(po)))` dla 2–3 wariantów granic. Lekcje 14.12:
- Whisper rozciąga słowo przed pauzą („program,” 9,26–10,32) — słowo wypada z napisów, gdy jego ŚRODEK leży w wycięciu.
- B3 potrafi źle nazwać błąd: „urwane »To«” w ERP było końcówką „…stroną”; sprawdź transkrypcję samego okna.
- Wypełniacz spleciony ze słowem bez ciszy („monotonna-eee”) — cięcie urywa słowo (edge_check A). Zostaw i daj MK do odsłuchu.
- Oś biblioteki z master_recut (marpasz) ≠ suma zakresów wpisu w prostym porządku? Sprawdź sklejki: koniec zakresu N = splices[N-1].

**Why:** 14.12 trzy rundy renderów na ERP/100 godzin/Kody przez ręczne poprawki bibliotek. **How to apply:** jedna poprawka = test słuchu → library_cut → render → bramki. Powiązane: [[kontrola-sklejek-przed-renderem]], [[studio-aktualizuj-od-razu]].
