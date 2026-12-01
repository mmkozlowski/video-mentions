---
name: lista-4-punkty-i-karta-tematu-w-pionie
description: W pionie 4. punkt listy wypadał poza panel 500 px (teraz wariant dense), a karta tematu chowała napisy na kilkanaście sekund (flaga captions_over_topic)
metadata:
  type: project
---

Dwie rzeczy, których nie widać w `--check`, a widać na klatce (01.12, rolki r2711):

1. `.zone-panel` ma 500 px wysokości (dolna strefa zakazana). Etykieta serii + nadtytuł + 4 wiersze listy = ~520 px,
   więc 4. punkt był ucinany przez `overflow:hidden`. Od 01.12 lista ≥ 4 punktów dostaje klasę `dense`.
2. `caption_blocks` chowa napisy pod każdą kartą, która dzieli z mową słowo ≥ 4 litery. Karta tematu
   (`fill_panel_gaps`) wisi długo i prawie zawsze coś dzieli, więc napisów nie było przez 10–15 s. Lek:
   `"captions_over_topic": true` w storyboardzie.

Sprawdzaj klatką w pełnej rozdzielczości (crop dolnego panelu), nie miniaturą. ADR:
`projects/recording-library/ai/decisions/2026-12-01-klipy-spoza-biblioteki-rolki-27-11.md`.
