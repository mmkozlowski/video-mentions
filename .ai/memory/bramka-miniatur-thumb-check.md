---
name: bramka-miniatur-thumb-check
description: miniatura YT bez <nazwa>.check.json z PASS (thumb_check.py, python3.13) nie idzie do podglądu ani do Studia; podglad.html tylko z thumb_preview.py
metadata:
  type: project
---

Od 10.12.2026 bramkę M miniatur mierzy `tools/thumb_check.py <miniatura> <wycinek.png>` (python3.13, bo tylko on ma cv2), a wynik ląduje w `<nazwa>.check.json` obok miniatury. `podglad.html` buduje `tools/thumb_preview.py`, który przepuszcza tylko PASS nowszy niż obraz. Studio nie pozwala wybrać miniatury bez PASS.

**Why:** MK 10.12, „żebyś zawsze to przechodził”: miniatury ep-bom przeszły okiem mimo złej geometrii.
**How to apply:** po każdej zmianie miniatury uruchom `thumb_check` od nowa z tym samym wycinkiem, którego użyła kompozycja. M4 i M6 dalej sprawdzasz okiem. ADR: `.ai/decisions/2026-12-10-bramka-miniatur-thumb-check.md`.
