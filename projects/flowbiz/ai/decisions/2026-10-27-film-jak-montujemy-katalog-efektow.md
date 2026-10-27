# Film „Jak montujemy video” jako katalog efektów

**Data:** 2026-10-27
**Status:** ✅ wdrożone (film, ekrany, klipy efektów); pilot rolki IG — plan

## Problem

Na Discordzie padło pytanie, jak montujemy wideo. Odpowiedź tekstem była, ale materiał
wizualny (grafika flow, film) powstawał iteracyjnie i zmieniał styl trzy razy:
czerń + pomarańcz klocków flowbiz → plansze wstawek YouTube → plansze z różnymi efektami.

## Decyzja

- **Styl wstawek YouTube** (`projects/youtube/Animation flowbiz youtube/CLAUDE.md`, `SPEC.html`):
  to są plansze, które „zawsze robimy przy montażach” — nie paleta klocków flowbiz.
- **Każda plansza inny wzorzec ruchu** — wszystkie 12 ze SPEC, podpisane w rogu. Film jest
  jednocześnie odpowiedzią na pytanie i katalogiem efektów do pokazania społeczności.
- **Bez planszy reklamowej** — film idzie do zamkniętej społeczności; zostaje małe logo w rogu.
- **Treść tylko z faktów w repo** (pamięć, ADR-y, commity). Rzeczy niepotwierdzone
  (narzędzie do pobierania filmów, CapCut — już nieużywany) wypadły z tekstów.
- **Scena w projekcie flowbiz** (`screens/how-we-edit-video/`), bo tu jest generator
  HyperFrames (`make.mjs` → `render.sh`). `make.mjs` dostał `ONLY_FORMATS` — ta scena
  ma tylko 16:9.
- **Nazwa sceny po angielsku** (`how-we-edit-video`), choć pozostałe sceny w `screens/`
  są po polsku — reguła nazewnictwa dla nowych plików. Migracja starych nazw: osobna zmiana.
- Następny krok: **pilot rolki IG** z głosem i twarzą Mateusza (dzielony ekran), konspekt
  w `final/how-we-edit-video/README.md`.

## Pułapki

Bramka `hyperframes check` 0.8.145 odrzuciła po drodze cztery rzeczy, które w przeglądarce
wyglądały poprawnie:

1. **Tween na `marginLeft` / `left`** → `gsap_non_transform_motion` (skacze o piksele).
   Belki: `scaleX` z `transform-origin`, pozycje kart w stylu inline, ruch tylko `x/y`.
2. **`querySelector` z template literal** → `template_literal_selector` (parser bundlera pada).
   Zamiast tego `getElementById(id).querySelector(":scope > …")`.
3. **Stos kart (rozjazd zlepka)** → `content_overlap`. To inny błąd niż zasłanianie:
   potrzebny `data-layout-allow-overlap`, nie tylko `data-layout-allow-occlusion`,
   na samym tekście.
4. **Kilka zdań kinetycznych w jednym miejscu pod maską** → `content_overlap` mimo że
   niewidoczne. Nieaktywne zdanie trzeba ukryć `opacity: 0`, maska nie wystarcza.

Powiązane: [`2026-10-10-animacje-systemu-czern-pomarancz.md`](2026-10-10-animacje-systemu-czern-pomarancz.md),
pamięć `.ai/memory/hyperframes-check-zaslanianie.md`.
