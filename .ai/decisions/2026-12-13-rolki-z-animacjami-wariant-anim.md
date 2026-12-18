# Rolki z animacjami: wariant `<klip>--anim` = gotowa rolka + warstwa ruchu i efektów

**Data:** 2026-12-13
**Status:** ✅ narzędzie wdrożone (gałąź `mmkozlowski/rolki-animacje-partia-01`) · partia 01 wstrzymana na bramkach B2/B3 oryginałów

> **18.12:** „Technology startup” (`jingle-odcinek-startup.mp3`, `jingiel-koniec-startup.mp3`) to utwór z Pixabay (Jonas Blakewood) — roszczenie Content ID na VacuActiv. Pliki usunięte, jingiel końca rolek = `jingiel-koniec-przedstawienie.mp3` (ElevenLabs). Zob. [2026-12-18-muzyka-allowlista-content-id](2026-12-18-muzyka-allowlista-content-id.md).

## Problem

MK 13.12 o próbkach animacji (`tools/motion_samples.py`, gałąź `rolki-animacje-probki`): „Animacje + dźwięki — rewelacyjnie to wygląda!”. Zakres: wszystkie rolki i shorty 9:16 czekające na publikację, każda jako nowa wersja obok oryginału, z bramkami B0–B5. Próbki działały tylko na 10-sekundowym fragmencie, a `studio_publish` przypina bramki do id klipu i wpuszcza tylko warianty znane ze spisu.

## Decyzja

1. **Wariant to storyboard `<klip>--anim.json` z kluczem `motion` i `"variant": "anim"`.** `package.py <klip>--anim --render` robi B1 (edge_check klipu), potem `motion_samples.render_full()`. Bierze gotową rolkę ze Studia (`<klip>__reels-F.mp4`), nakłada ruch (HyperFrames) i efekty z `assets/sfx` w klatce pojawienia się elementu, a wynik zapisuje do `final/samples/<klip>--anim__reels-F.mp4`. Głos, cięcia, plansze i muzyka zostają 1:1, na końcu limiter −1,5 dBTP.
2. **Bramki zostają przypięte do id klipu.** B2/B3 puszczamy z `--file` na plik wariantu (`qa/<klip>.json`). `studio_publish` liczy klip jako `variant.split("--")[0]`, więc przepuszcza wariant bez zmian w kodzie. Nowa karta wariantu wymaga pełnego eksportu (scalenie).
3. **Scorecard:** wariant z `motion` dziedziczy hook, plansze i CTA po bazowym storyboardzie i liczy się jako rolka, nie reklama.
4. **Jingiel i intro to wymienna warstwa** (✅ MK 13.12: intro 4 „uruchomienie systemu” na start, −16 dB; na planszy końcowej zakończenie jingla odcinków „Technology startup” (`jingiel-koniec-startup.mp3`, kotwica `end-N`). Ten sam utwór gra w odcinkach na stopklatce i pod przedstawieniem: `STING_FILE`, `ins-intro-b` z offsetem 1,6 s) (`sound_layers`). Zmiana pliku nie wymaga ponownego renderu obrazu: `package.py <wariant> --finalize-only`.
5. Nowe elementy stylu D/A/B: `form_fill` (okno systemu z polami i przyciskiem w pasku), `pdf_counter` (PDF rośnie stronami, drukarka, etykieta na paczce), `icon_pops`, `slots`, `overload`, `sound`, `whip` bez dubla szumu. Okna mieszczą się między napisami a strefą Reels (y 1262–1660) i zakrywają panel planszą (`cover`), bo spod okna wystawały litery.

## Pułapki

- **Rolki sprzed 08.12 nie mają zapisów B2/B3.** Warstwa ruchu dziedziczy ich błędy cięcia, więc wariant oblewa bramki, choć animacja jest czysta (o14-b1, o14-b3, ch-doram-6 13.12). Najpierw poprawka cięć oryginału, potem `--anim`. Kotwice to słowa, więc animacje same przesuną się za nowymi cięciami.
- Elementy u góry kadru wchodzą dopiero po hooku (pamięć `pion-strefy-zakazane-reels`); okno na ekranie kalkulatora zasłaniało kwotę, dlatego zostały same dźwięki.

Powiązane: [[2026-12-10-eksport-studia-scala-spis]], skill `montaz-wideo` §4.

## Okładka rolki technicznej: karta kontekstu (propozycja 13.12, czeka na akceptację MK)

MK 13.12 o „Tkaninie”: „nie wiadomo, od czego tu zaczynam, jaki jest problem, a tu jest konkretny problem dla konkretnej fabryki”, a o okładkach: „żeby zaciekawiły”. Element `context_card` (warstwa --anim) przykrywa nagłówek bazy na szwie od klatki 0 do końca hooka: **kto** (branża, bez nazwy firmy) + **problem jako pytanie z liczbą z nagrania**. Po akceptacji: do WYTYCZNE §7 (okładka) i do `hook.poster_split` bazy, żeby nowe rolki miały ją bez warstwy.

## Okładki rolek v3: rzecz z transkryptu + hasło (zlecenie MK 13.12 przez managera marketingu, „drugi raz”)

Zastępuje próbę z `context_card` i `product_cover` wyżej (te zostają jako elementy warstwy). `tools/reel_cover_scene.sh` (Codex image_gen, 0 kr) robi pionową scenę z RZECZĄ, o której MK mówi (produkt, materiał, hala, branża): bez ludzi, tekstu i logo. `tools/reel_cover.py` kładzie pigułkę branży, hasło w polach (opcjonalnie z dużym czerwonym przekreśleniem), podpis na podkładce, odznakę narzędzia i mniejszą twarz z `~/Youtube Projects/_miniatury/cut-*.png`. Paleta poza zielenią (grafit + bursztyn / papier + atrament). Wzory: `packaging/covers/v3/` (tkanina: produkt, pola: fabryka, kody: przekreślenie). Status: czeka na wybór MK, potem schemat dla wszystkich rolek i shortów. Reguła „pół na pół” z 10.12 (kontrola N) do zmiany po decyzji.
