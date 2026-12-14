---
name: kontrola-sklejek-przed-renderem
description: Każdą poprawkę cięcia odcinka/montażu roboczego sprawdzaj splice_guard (--check, sekundy) PRZED renderem; Whisper pomija urwane słowo zamiast je zapisać
metadata:
  type: feedback
---

Poprawka cięcia → najpierw `tools/episode_round.sh <id> --check` (odcinek z mastera) albo `rough_cut.py <plan> --check`; render dopiero po ✓. Pełną rundę puszczaj `tools/episode_round.sh <id>`, nie skryptem obok w `build/`.

**Why:** MK 14.12 „gdzie jest wąskie gardło” — VacuActiv 15 rund po 35 min; błędy cięcia wychodziły dopiero w B2/B3. Krawędź dociągana do najcichszego okna trafiała w dołek między sylabami.

**How to apply:** urwanej sylaby nie szukaj w transkrypcji („źliwe”) — Whisper ją pomija razem z sąsiednimi słowami; szukaj BRAKUJĄCYCH słów (splice_guard robi to wyrównaniem). Nowa uwaga B3 w niezmienionym miejscu → sprawdź na źródle, nie odpalaj rundy w ciemno. ADR: `.ai/decisions/2026-12-14-kontrola-sklejek-przed-renderem.md`. Powiązane: [[baza-bledow-ciecia]], [[kotwice-sklejki-odcinkow]].
