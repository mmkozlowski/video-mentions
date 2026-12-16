---
name: okladki-pytanie-w-kontekscie
description: Okładka rolki = pełny kadr MK (bez wycinania) + pytanie osadzone w kontekście tej rolki (system/branża) + element systemu w kadrze; generowane w Higgsfield z prawdziwej klatki
metadata:
  type: feedback
---

Okładka rolki: prawdziwa klatka MK w całości (twarz bez zmian), duże pytanie na ciemnozielonym dole, a w kadrze element systemu (formularz, ekran), który daje kontekst. Pytanie nie może być ogólne („ile pól potrzebujesz?”) — ma mówić, o czym jest rolka („ile pól w kartotece ERP?”).

**Why:** MK 14.12 zaakceptował zestaw 12 okładek („o to chodziło!”, tailnet okladki-kontekst-2026-12-14). Wcześniej: okładki v4 z wyciętą głową „dziwne”; z wariantów Higgsfield podobały się „15 PÓL CZY 3?” i ten z formularzem w dłoni, „bo pokazuje system i daje kontekst”, ale komunikat musi być „osadzony w kontekście dla każdej rolki”.

**How to apply:** GPT Image 2.6 w Higgsfield (`auto`, 9:16, high, 2k, ~2 kredyty), klatka z gestem jako `image_references`, prompt „keep the man exactly”. Po generacji porównaj twarz z klatką i sprawdź polskie znaki. Powiązane: [[studio-aktualizuj-od-razu]].

**MK 16.12 — etykieta serii i branży:** nad nagłówkiem pigułka „AI W PRAKTYCE” (bursztyn) + branża ogólnie („PRODUKCJA”, „HURTOWNIA”, „E-COMMERCE”, „HANDEL B2B”; bez nazwy klienta). Rolka bez branży (ogólna o AI) = sama „AI W PRAKTYCE”. Okładka musi być podpięta w Studiu jako `thumb` wariantu głównego, inaczej MK jej nie widzi. Uwaga: `export_studio.py` przy kolejnym eksporcie podmienia `thumb` na klatkę z filmu, więc po eksporcie trzeba okładkę podpiąć ponownie.

**16.12 — wzór v6 (decyzja cmo, A7 weryfikatora cto):** hasło w polu x 130–950 i dół ≤ 1640 (kadr 1080×1920), bez tolerancji; krój zmniejszasz albo łamiesz linię, pytania nie skracasz. Składa `tools/reel_cover_text.py` (main 80d1d89) na obrazach v5, krój Anton. Każde słowo hasła musi paść w rolce (A3), bez generowanych ludzi w scenie (C3). Pułapka: klatka 0 filmu `--anim` to okładka wklejona w storyboardzie (`cover_image`, 0,8 s), więc nowa okładka bez ponownego renderu rolki oblewa A5.

**16.12 — kolejność i pułapki po renderze rolek:** najpierw film (`studio_publish.py <plik>`), potem okładka (`--cover`), bo A6 wymaga okładki nowszej niż film. Przed publikacją porównaj dźwięk nowego renderu ze starym (korelacja PCM): ponowny render Oferty (`ch-offers-1-oferta-5-minut--anim`) dał inne cięcie i uciął „Z” w „Zbiera”, a B1 tego nie złapał. Wtedy zostaw treść starej wersji i podmień tylko klatki okładki.
