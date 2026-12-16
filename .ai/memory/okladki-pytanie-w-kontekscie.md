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
