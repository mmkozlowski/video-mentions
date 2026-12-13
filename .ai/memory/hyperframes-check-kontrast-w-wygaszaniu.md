---
name: hyperframes-check-kontrast-w-wygaszaniu
description: hyperframes check liczy kontrast w środku wygaszania sceny i na tekście schowanym przez overflow:hidden — fałszywe FAIL-e; twarde cięcia i podmiana treści zamiast przewijania
metadata:
  type: feedback
---

`hyperframes check` (0.8.145) próbkuje kontrast i `canvas_overflow` także w klatce, w której scena się wygasza
(`opacity` 1→0), oraz na wierszach schowanych pod `overflow: hidden`. Przy AI.EXE (12.12.2026) dało to ~50 ostrzeżeń
kontrastu i „Check failed”, choć każdy widoczny kadr był czytelny.

**Why:** narzędzie widzi ciemny tekst na niebieskim pulpicie w połowie fade-outu i tekst przewijanej tabeli poza oknem.

**How to apply:** między scenami rób twarde cięcia (ruch niosą wejścia), zamiast wygaszać całe sceny. Przewijaną listę
rób jako stałą liczbę wierszy z podmienianą treścią (`onUpdate`), a nie przesuwaj długiej listy `y`. Inne pułapki tej sesji:
VT323 skleja „fi” (wyłącz ligatury); biały na `#ff7a1a` = 2,6:1, użyj `#d4500a`. Pełniej:
`projects/ai-exe/ai/decisions/2026-12-12-ai-exe-styl-pulpit-hyperframes.md`. Powiązane: [[hyperframes-check-zaslanianie]].
