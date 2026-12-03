---
name: hyperframes-check-zaslanianie
description: Bramka `hyperframes check` — zwolnienie z zasłaniania działa tylko na zasłanianym tekście; content_overlap wymaga osobnego allow-overlap; scrim od 0,6 krycia liczy się jako zasłonięcie
metadata:
  type: feedback
---

`hyperframes check` (0.8.x) zgłasza tekst zasłonięty innym elementem. Zwolnienie
`data-layout-allow-occlusion` działa **wyłącznie na samym zasłanianym tekście** — nie na
elemencie, który zasłania, i nie dziedziczy się w dół drzewa. Warstwa przyciemniająca
(scrim) o widocznym kryciu ≥ 0,6 też liczy się jako zasłonięcie.

**Why:** przy animacjach flowbiz (10.10.2026) atrybut postawiony na kontenerze nakładki
nic nie dawał, a bramka blokowała render, choć kadr wyglądał poprawnie.

**How to apply:** zwolnienie stawiaj na konkretnym węźle tekstowym, który ma być
przykryty (np. tekst pod przelatującą kartą); scrim pod tekstem trzymaj poniżej 0,6 albo
zwolnij tekst, który świadomie leży pod nim. Przykład: `projects/flowbiz/screens/`.

**`content_overlap` to osobny błąd od zasłaniania** (27.10.2026, film „jak montujemy”).
Stos kart, który się celowo rozjeżdża, wymaga na samym tekście **`data-layout-allow-overlap`**
— `allow-occlusion` go nie zwalnia. Tak samo kilka zdań typografii kinetycznej w jednym
miejscu: schowane pod maską (`overflow:hidden` + `yPercent`) i tak liczą się jako nakładka —
nieaktywne zdanie trzeba ukryć `opacity: 0`.

Ta sama sesja, dwa inne odrzucenia bramki: tween na `left`/`marginLeft`
(`gsap_non_transform_motion` — rób `x`/`scaleX`) i `querySelector` z template literal
(`template_literal_selector` — użyj `getElementById(id).querySelector(":scope > …")`).
ADR: `projects/flowbiz/ai/decisions/2026-10-27-film-jak-montujemy-katalog-efektow.md`.
