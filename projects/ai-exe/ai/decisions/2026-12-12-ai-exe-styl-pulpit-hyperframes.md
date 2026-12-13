# AI.EXE: styl „Pulpit” w HyperFrames, Higgsfield tylko na próbę

**Data:** 2026-12-12
**Status:** plan (próbka 01 gotowa; 13.12 MK wybrał temat A i zaakceptował kierunek próbki, pozostałe decyzje otwarte)

## Problem

Brief 4 (animacje techniczne) i tor 7 (ABC AI) chcą serii 30–45 s „schemat składa się na oczach widza” w stylu C2 „Pulpit”
(okładki cmo z 12.12). Trzeba było ustalić, jak to robić tanio i powtarzalnie oraz czy Higgsfield ma tu jakąś rolę.
W cmo klient MCP Higgsfielda odrzucał wyniki generacji.

## Decyzja

1. **Cała animacja kodem w HyperFrames**, jeden `compositions/index.html` na odcinek, 1080×1920, 30 kl./s. Polskie napisy
   i UI z HTML są ostre, a zmiana tekstu kosztuje 0 kr (ta sama zasada co [[ekran-produktu-hyperframes]]).
2. **Ikony pikselowe z map znaków w JS → SVG** (`ICONS` w index.html), a nie z generatora. Są deterministyczne, ostre przy
   `shape-rendering: crispEdges` i animowalne.
3. **Higgsfield tylko na próbę w jednym obrazku** (gpt_image_2_6, 1 kr): sprawdzenie, czy wyniki wracają (wracają, `jobs_wait`
   zwrócił URL), i kadr stylu ikon. Dalsze generacje wstrzymane decyzją MK z 12.12 („na razie same pomysły”).
4. **Kroje:** Inter Display ExtraBold (nagłówki), Inter SemiBold/Bold (UI), VT323 (linia poleceń), JetBrains Mono (paski) —
   wszystkie OFL, lokalnie w `compositions/fonts/`.

## Pułapki

- `hyperframes check` mierzy kontrast także **w trakcie wygaszania sceny** i na tekście ukrytym przez `overflow: hidden`.
  Wygaszanie całej sceny dawało dziesiątki fałszywych błędów kontrastu, a przewijany arkusz — tekst „poza kadrem”.
  Rozwiązanie: twarde cięcia między scenami (wejścia niosą ruch) i arkusz z 10 stałymi wierszami, w których podmieniamy treść.
- VT323 ma ligaturę „fi” („firmy” wygląda jak „fırmy”) → `font-variant-ligatures: none` na linii poleceń.
- Biały tekst na `#ff7a1a` ma kontrast 2,6:1. Pomarańcz CTA to `#d4500a` (≈4,2:1).
- Pieczątka nachodząca na wiersz to celowe nałożenie → `data-layout-allow-overlap` na zasłanianym tekście
  ([[hyperframes-check-zaslanianie]]).

Powiązane: koncepcja `../2026-12-12-koncepcja-ai-exe-i-shorty-asystent-ai.md`, pamięć `.ai/memory/hyperframes-check-kontrast-w-wygaszaniu.md`.
