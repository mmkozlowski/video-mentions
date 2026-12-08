---
name: korekta-znaczeniowa-transkryptu
description: Przejęzyczenia znaczeniowe („wyboru” zamiast „wyrobu”, „architektura informacji” zamiast „systemu”) przechodzą przez skaner zająknięć — przed cięciem Claude czyta transkrypt z kartą odcinka i oznacza każde podejrzane miejsce
metadata:
  type: feedback
---

08.12.2026 Mateusz wyłapał w gotowych rolkach dwa błędy, których nie widział żaden automat:
- r2711-z8 (i wcześniej o14-b1): „Tkanina nie wchodzi do bill of materials **wyboru**, wyrobu” — złe słowo,
  od razu poprawione; Whisper skleił „materials wyboru,” w jedno rozciągnięte słowo (1,84 s).
- o14-b3: „zmienić architekturę **informacji**, architekturę [przepraszam] systemu” — zły termin z autokorektą;
  w pierwszym montażu wycięto tylko „przepraszam”, „informacji” zostało.

**Why:** skaner zająknięć szuka długich słów i powtórek akustycznych; poprawne akustycznie, ale złe znaczeniowo
słowo przechodzi. Mateusz pyta, „czy przed cięciem ktoś wyłapuje błędy z kontekstu” — od teraz tak.

**How to apply:** przed pierwszym cięciem przeczytaj cały transkrypt z kartą odcinka/rolki i słowniczkiem tematu;
wypisz: czas, co padło, co miało paść. Autokorekty „X… Y” wycinaj sam (pierwsza próba, dołek RMS). Zamiany
słów/terminów, których nie da się wyciąć bez zmiany sensu → lista dla Mateusza PRZED renderem. Szczegóły:
WYTYCZNE-MONTAZU §2. Powiązane: [[whisper-skleja-zajakniecia]], [[whisper-znaczniki-ucinaja-koncowki]].
