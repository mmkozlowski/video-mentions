---
name: morf-z-pary-zdjec
description: Transformację przed/po generuj z pary PRAWDZIWYCH zdjęć jako start_image + end_image — model dorabia tylko przejście; poziomego wyniku nie wolno przyciąć do 9:16
metadata:
  type: reference
---

Najmocniejszy dowód w reklamie narzędzia do zdjęć to **ten sam kadr, przed
i po**. Da się go zrobić bez ani jednej zmyślonej klatki brzegowej: model
dostaje `start_image` = zdjęcie przed i `end_image` = zdjęcie po, więc pierwsza
i ostatnia klatka są realnym materiałem, a AI wypełnia wyłącznie środek.
Bez `end_image` model halucynuje własny kadr końcowy i cały dowód przepada.

**Model: `minimax_h3`** — 5 s, 2560×1440, 10 kr (zmierzone 2026-09-01).
Alternatywy z rolą `end_image`: `kling3_0` pro + `sound: off` (8,75 kr, ale
1920×1080) i `flux_3_video` 1080p (**45 kr** — odpada). 2K daje zapas na najazd
i przycięcie w kadrze pionowym, więc te 1,25 kredyta więcej zwraca się od razu.

**Prompt musi wyliczyć Z NAZWY sprzęty, które mają NIE drgnąć.** Samo „static
camera" nie wystarcza — model przesuwa meble i przebudowuje wnętrze. Działa:
„the sofa, table, cabinet and television stay EXACTLY the same and never move
or change shape" + „locked-off camera, zero camera movement, identical framing
from first to last frame" + „no camera pan, no zoom". Osobno wypisz to, co MA
się pojawić (poduszki, koc, roślina), inaczej model zmienia oświetlenie i nic
więcej.

**Wyniku 16:9 NIE przycinaj do 9:16.** `story.py → build_video()` robi
`scale=increase,crop`, co na poziomym zdjęciu wnętrza zostawia 31 % szerokości
i wycina pół pokoju. Poziome ujęcia przechodzą przez `tools/frame916.py`
(pasmo ostro na rozmytym tle z niego samego) i trafiają do `build/screens/`
jako gotowe piony. Patrz [[nigdy-nie-rozciagaj-kadru]].

**Plansza PRZED/PO ma węższe pasma niż kadr.** Dwa pasma 16:9 na pełnych
1080 px to 1242 px wysokości, a między dolną krawędzią chrome (~190 px)
a pierwszą linią napisu (1330 px) jest tylko 1110 px — dolne zdjęcie wchodziło
pod napis. 920 px szerokości daje stos 1054 px i mieści się z zapasem.

**Nie generuj tym wyników, których produkt nie wyprodukował.** Brakującą parę
(u nas: „pusty pokój" i zdjęcie biznesowe) dałoby się dorobić w kwadrans — to
byłby fałszywy dowód jakości narzędzia, niezależnie od tego, jak ładnie wyszedł.
Kredyty idą na przejścia między prawdziwymi klatkami i na ujęcia aktorskie,
brakujące pary zamawiamy z produkcji.

**Why:** kusi, żeby transformację napisać promptem („pokój staje się ładniejszy")
— wychodzi wtedy ładny film o niczym, bo widz nie ma pewności, że to jedno
mieszkanie. Cała siła formatu siedzi w tym, że klatka brzegowa jest prawdziwa.

**How to apply:** znormalizuj obie klatki do identycznych wymiarów, wgraj przez
`media_upload` + `media_confirm`, potem `generate_video_batch`. Przed wydaniem
budżetu na całą serię zrób JEDEN test i obejrzyj go klatka po klatce. Decyzja
i pułapki: `projects/adresflow/ai/decisions/2026-09-01-kampania-cale-studio-ai.md`.
Limity API: [[higgsfield-mcp-limity]], hook: [[hook-messenger]].
