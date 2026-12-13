---
name: qa-review-niedeterministyczny-override
description: B2 (qa_review) zgłasza różne błędy na tym samym dźwięku — fałszywy alarm sprawdzaj transkrypcją i przepuszczaj --override z powodem
metadata:
  type: project
---

`qa_review.py` (B2) jest niedeterministyczny: ten sam dźwięk o14-b3 przeszedł, a godzinę później dostał FAIL C/D/E. Zgłoszenia, których czysta transkrypcja nie potwierdza, albo zdanie tak powiedziane przez MK (nie wynik cięcia), przepuszczamy `--override "powód" --by "claude (do potwierdzenia przez MK)"`, a w raporcie wymieniamy je jako do potwierdzenia przez MK.

**Why:** ponowny render na fałszywy alarm nic nie zmienia, a pętla poprawek trwa w nieskończoność.
**How to apply:** najpierw dowód (Whisper na wycinku, RMS), potem override; nigdy override bez sprawdzenia. Zobacz [[rolka-bez-surowki-ciecie-z-mastera]].
