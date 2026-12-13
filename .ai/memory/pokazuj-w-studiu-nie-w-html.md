---
name: pokazuj-w-studiu-nie-w-html
description: MK 14.12 — rolki, okładki, stany i decyzje pokazujemy w Studiu, nie jako strony HTML (podglad.html) w tailnecie
metadata:
  type: feedback
---

MK 14.12: „czemu tworzysz mi jakieś HTML, przecież mamy do tego całe Studio”. Plan, stan publikacji, odcinki, rolki, analizy pokazujemy w Studiu (warianty przez studio_publish/export_studio, karty pipeline z `studio_video` i decyzjami w `blockers`, materiały odcinka przez API). Tailnet tylko na pliki wynikowe (MP4, PNG, PDF) — bez `podglad.html`.

**Why:** MK pracuje w Studiu; osobne strony rozpraszają i dublują stan.
**How to apply:** po renderze — Studio + ewentualnie link do samego pliku; decyzje do MK jako `blockers` w karcie, nie jako sekcja strony. Zob. [[anim-dziedziczy-bramki-oryginalu]].
