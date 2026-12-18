---
name: muzyka-tylko-z-allowlisty
description: Muzyka w filmach tylko z MUSIC_ALLOWED (package.py) — dwa roszczenia Content ID na Pixabay (10.11 The Mountain, 18.12 Jonas Blakewood jako „jingiel”); nazwa pliku nie mówi, skąd jest utwór
metadata:
  type: project
---

Każdy plik muzyki (tło, jingiel, stopklatka, `sound_layers` rolek `--anim`) musi być w `MUSIC_ALLOWED` w `projects/recording-library/tools/package.py` z pochodzeniem, datą i sha256. Domyślnie muzyka generowana (ElevenLabs), Biblioteka audio YouTube tylko jako zapas. Pixabay nigdy: usunięty z repo i z `~/Repo/video-mentions/music`, nazwy w `MUSIC_BLOCKED`.

**Why:** 18.12 odcinek VacuActiv dostał roszczenie, bo `jingle-odcinek-startup.mp3` był utworem Pixabay Jonasa Blakewooda pod nazwą wyglądającą na nasz jingiel ElevenLabs. MK myślał, że to wygenerowane. Pierwsze roszczenie (The Mountain) było 10.11 i poprawiono tylko domyślny utwór, nie źródło.

**How to apply:** nowy utwór = najpierw ustal pochodzenie (wygenerowany na nasze konto albo Biblioteka audio YouTube), potem wpis w `MUSIC_ALLOWED`. Zbuforowane wstawki (`final/samples/ins-*`) niosą muzykę z chwili renderu — po zmianie muzyki wstawki przerenderuj. Gotowy plik sprawdzasz `tools/music_scan.py --ref <zakazane utwory>` (GCC-PHAT, próg 20); zwykła korelacja przegapia jingiel pod muzyką planszy. ADR: `.ai/decisions/2026-12-18-muzyka-allowlista-content-id.md`. Powiązane: [[audio-lektor-muzyka]], [[muzyka-ciagla-w-sklejce]].
