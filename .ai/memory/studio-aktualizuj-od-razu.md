---
name: studio-aktualizuj-od-razu
description: Każdy wynik, który przeszedł bramki, od razu do Studia (studio_publish) — MK przegląda wszystko w Studiu, nie czeka na raport zbiorczy
metadata:
  type: feedback
---

Gotowa wersja (rolka, odcinek, pilot) po zielonych B1–B3 → `studio_publish` w tej samej chwili, nie partią na końcu pracy.

**Why:** MK 14.12: „pamiętaj, żeby aktualizować Studio od razu… żebym później mógł sobie to wszystko przejrzeć”. Wyniki pokazujemy w Studiu, nie w HTML ani w raporcie (zasada 14.12).

**How to apply:** w skryptach partii `studio_publish` zaraz po bramkach każdej pozycji; FAIL nie blokuje publikacji pozostałych. Pliki, których Studio nie obsługuje (szkice okładek PNG), → `~/tailnet-pliki/` z linkiem. Powiązane: [[kontrola-sklejek-przed-renderem]].
