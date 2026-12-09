# Odcinek 14 (ep-bom) — skrypty montażu

Przeniesione 09.12.2026 z `~/Youtube Projects/27-11/_robocze/` (decyzja: skrypty, które zostają, leżą w repo —
skill `montaz-wideo` §2). **To szkic spoza standardu** — docelowo odcinek powstaje ze storyboardu
`packaging/storyboards/ep-bom.json` przez `package.py` + `assemble_episode.py` (wzorzec `ep-8-wdrozen`, WYTYCZNE §6a).

Wyniki (out/, graphics/, 12 GB) zostają poza gitem w `_robocze/`; skrypty liczą ścieżki od własnego katalogu,
więc uruchamiasz je z `_robocze/` (kopia robocza) — ta kopia jest wersjonowana razem z poprawkami.

| Skrypt | Co robi |
|---|---|
| `edl_odcinek14.py` | bloki i zakresy cięć na nagraniu źródłowym (bom3/bom4), przełączniki decyzji MK `CUT_23` (2), `CUT_18` (10), `CUT_NEXT` (4) |
| `episode14_plan.py` | dodatki (plansze, odsłanianie punktów, przybliżenia `ZOOM_POINTS`), `SRC_CUTS`, `EDGE_FIX` z bramki, rozdziały, `HOOK`, `NOTE_OM` (decyzja 3), `RHYTHM_ZOOMS` |
| `episode14_hook.py` | warianty cold openu z domkniętych zdań (v1–v3) |
| `episode14_connectors.py` | łączniki przed rozdziałami jak `ins-case-*` z ep-8-wdrozen (forma forest / scena AI) |
| `build_graphics.py` | plansze HTML → PNG (Chrome headless), stany odsłaniania `<panel>-r<k>` |
| `render_episode.py` | składanie: teaser → jingle → przedstawienie → treść z łącznikami → wstawka → CTA → Subskrybuj → pożegnanie |
| `episode14_cuts.py` | plan ujęć z czasem w odcinku (segmenty) |
| `episode14_gate.py` | B1 na KAŻDYM ujęciu: source_cuts, tekst końca/początku z kontekstem, stuki, poziom krawędzi; `VERIFIED` = sklejki potwierdzone testem |
| `episode14_export.py` | eksport do `build/library/ep-bom/` (master, segments, splices, episode.json) → `edge_check.py ep-bom`, `qa_review.py ep-bom`, `qa_independent.py ep-bom`, `studio_publish.py` |
| `render_rough.py` | źródła (CAM, SCREEN, OFFSET), słowa Whispera, snap |

Kolejność: `render_episode.py AB` → `episode14_gate.py AB` → `episode14_export.py AB` → `tools/edge_check.py ep-bom`
→ `tools/qa_review.py ep-bom` → `tools/qa_independent.py ep-bom` → `tools/studio_publish.py final/samples/ep-bom__youtube-AB.mp4`.

Pułapki (09.12): ffmpeg `crop` trzyma `iw/ih` z konfiguracji — pozycję przybliżenia liczymy z `Z` wprost; cache ujęć
ma w kluczu `FILTER_VERSION` — zmiana kodu filtra bez zmiany planu musi go podbić, inaczej render bierze stare ujęcia.

`filler_scan.py` + `filler_verify.py` (09.12): wypełniacze, których Whisper nie widzi — garb o stałym poziomie 0,35–0,9 s
między dołkami, potem sklejka bez garbu i porównanie transkrypcji (tekst bez zmian = wypełniacz do wycięcia).
`python3.13 filler_scan.py | awk -F' \\| ' '{print $3, $4}' | python3.13 filler_verify.py`
