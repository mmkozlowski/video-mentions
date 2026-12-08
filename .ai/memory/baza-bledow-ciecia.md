---
name: baza-bledow-ciecia
description: Każdy błąd cięcia (notatka MK albo detekcja) → wpis w projects/recording-library/qa/cut-errors.jsonl w commicie z poprawką; przed cięciem czytaj
type: feedback
---
`projects/recording-library/qa/cut-errors.jsonl` — jeden błąd na linię (id, wersja, gdzie, kategoria A–G, czasy,
słowa, **przyczyna ustalona na nagraniu**, poprawka, reguła, źródło, cause_group). Podsumowanie przyczyn:
WYTYCZNE §2 „Gdzie i dlaczego urywamy”. Wersja odrzucona przez MK → przypadek w `tools/qa_regression.py`
(migawka `qa/regression/<id>-<wersja>.segments.json` + `.transcript.json`, pliki wideo v2 w
`~/Media/flowbiz-wideo/projects/recording-library/qa-regression/`).

**Why:** MK 08.12 — sześć rolek v2 wróciło z urwaniami i zająknięciami, które kontrola przepuściła; bez bazy każda
sesja popełniała te same błędy od nowa (znacznik Whispera zamiast dźwięku).

**How to apply:** przed cięciem przeczytaj bazę; po renderze `tools/qa_review.py <id>` (bramka w `studio_publish`).
Kontrola krawędzi źródłowych złapała przy poprawkach 9 nowych, prawdziwych błędów w „naprawionych” rolkach —
FAIL najpierw weryfikujesz na nagraniu, a nie luzujesz progu. [[whisper-krotki-wycinek-zmysla-slowa]]
