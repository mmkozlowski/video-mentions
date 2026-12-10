---
name: historia-wersji-studia-po-formacie
description: versions.json jest po nazwie pliku — studio_publish łączy historię formatu karty (format_versions); pełny eksport nadal liczy po stem
metadata:
  type: project
---

Rejestr `exports/versions.json` jest kluczowany nazwą pliku. Od 10.12.2026 `studio_publish.py` składa `versions` formatu przez `format_versions()`: dotychczasowa historia formatu, wpisy nowego pliku i poprzedni plik bez wpisu. Zmiana sufiksu palety (F → G) nie zeruje więc numeru wersji w Studiu.

**Why:** ep-bom v2j (plik -F po -A) wyszedł w Studiu jako v1, a uwagi MK dostały zły numer wersji.
**How to apply:** nowy render tej samej karty możesz publikować pod inną nazwą, ale tylko przez `studio_publish`. Pełny eksport (`export_studio.main`) dalej liczy historię po stem i ją zgubi. ADR: `.ai/decisions/2026-12-10-historia-wersji-po-karcie-i-formacie.md`.
