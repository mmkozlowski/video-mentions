---
name: whisper-znaczniki-ucinaja-koncowki
description: Koniec słowa ze znacznika mlx whisper turbo wypada przed cichą końcową głoską („ć”, „p”, „m”) — cięcie po znaczniku urywa słowo; koniec zakresu bierz z obwiedni RMS, a bramką jest edge_check.py
metadata:
  type: project
---

08.12.2026: r2711-a2 kończył się na „dost…” (zakres 821,75, „p” do 821,96), r2711-j3 na „robi…” (1213,31 vs
1213,52) i „rusza…” (1262,59 vs 1262,72), r2711-z8 na „kolore…” (493,93 vs 493,96). Mateusz pytał, czy „nie
domawia” — domawia, końcówki są w nagraniu (cichsze, −30…−45 dB), ucinał je pipeline: `render_pion.plan()` liczy
koniec jako znacznik końca słowa + 0,15 s, a znacznik turbo kończy słowo za wcześnie.

**Why:** obecny `end_fix` (koniec wg RMS) był wpisywany ręcznie tylko tam, gdzie ktoś usłyszał błąd.

**How to apply:** koniec cięcia = trwały spadek obwiedni do ciszy, nie znacznik; rolka kończy się 0,3–0,5 s ciszy
(eksport dogrywa ją, gdy w nagraniu jej nie ma). `package.py --render` woła `tools/edge_check.py` i wstrzymuje
render przy urwanym końcu; do Studia przy częściowym worktree tylko `tools/studio_publish.py`.
Pomiary metod 08.12 (WYTYCZNE-MONTAZU §2): stary pipeline 322 ms za wcześnie średnio, turbo na wycinku 64 ms,
large-v3 + wav2vec2 36 ms (ale zgubił 2 słowa), obwiednia 35–65 ms. Domyślnie: tekst turbo, koniec z obwiedni + ogon
nagrania 0,3–0,45 s. Bez surówki na maszynie `build_clips` zostawia poprzedni wpis (inaczej `filler_spans` gubi cięcia). Powiązane: [[korekta-znaczeniowa-transkryptu]].
