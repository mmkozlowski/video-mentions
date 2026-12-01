---
name: pauza-w-zdaniu-to-zaciecie
description: Pauza 0,4–0,6 s w środku zdania brzmi jak zacięcie (MK 01.12) — skracaj do ~0,25 s z sygnału; koniec zdania zostaje; Whisper rozciąga słowo na ciszę
metadata:
  type: feedback
---

MK 01.12 o rolce A8 („Nie pisz AI o swojej firmie, daj mu się… [0,6 s] …przepytać”): „jak byłby to koniec zdania,
to ok, ale w trakcie zdania wygląda, jakbym się zaciął”.

**Why:** cięcie po czasach słów nie widzi takiej pauzy — Whisper rozciągnął „się” do 1 s, więc między słowami nie było
„dziury”. Do tego cisza na sklejce składa się z ogona jednego kawałka i początku drugiego (0,15 + 0,65 s).

**How to apply:**
- Pauzy wykrywaj sygnałem (`silencedetect -42 dB`, szum nagrań ~−71 dB), klasyfikuj po słowie przed ciszą:
  kropka/pytajnik **i** następne słowo wielką literą = koniec zdania (Whisper wstawia kropki w środku zdania,
  np. „użytkowników. nawet przy 50–100” na sklejce dwóch podejść).
- W zdaniu > 0,38 s → po 0,12 s z każdej strony; koniec zdania > 0,65 s → po 0,25 s. Krótsze cięcia niż ~0,15 s
  nie mają sensu (sam przeskok obrazu).
- Słowo, któremu Whisper wpisał start w wyciętą ciszę, przypisz do NASTĘPNEGO kawałka — inaczej znika z napisów
  (tak zniknęły „Patrzysz” i „Ten”). Kontrola: liczba słów przed i po skracaniu ta sama.
- Wzór: `~/Youtube Projects/27-11/_robocze/export_library_clips.py` → `tighten()`. Reguła w `WYTYCZNE-MONTAZU.md` §2.
