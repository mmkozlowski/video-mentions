# Muzyka tylko z allowlisty: drugie roszczenie Content ID na utwór z Pixabay

**Data:** 2026-12-18
**Status:** ✅ wdrożone (`package.py` `MUSIC_ALLOWED` / `require_licensed_music`, test `test_music_allowlist.py`)

## Problem

Dwa roszczenia Content ID na utwory z Pixabay:

1. **10.11.2026** „The Mountain” (`the-mountain-technology-562622.mp3`, We Are Era Music AB), wtedy domyślne tło
   `package.py`. Zamiana na „Way Back Home” z Biblioteki audio YouTube (commit 320750f).
2. **18.12.2026** odcinek VacuActiv (https://youtu.be/PA8su62ETvo, render `vacuactiv-anon-2026-12-17`):
   „Technology Corporate Digital…” od Jonasa Blakewooda. Na razie bez wpływu na zasięg i kanał.
   Mateusz: „znowu to samo!”, „ja myślałem, że to jest wygenerowane, ten dźwięk”.

## Diagnoza

Utwór nie przyszedł ze storyboardu ani z domyślnego tła. Wszedł jako **jingiel**:

- 13.12 (322b28e, wybór MK „Technology startup” (B)) dodano `assets/music/jingle-odcinek-startup.mp3`.
  To **ten sam utwór** co `jonasblakewood-technology-startup-533868.mp3` z Pixabay: ta sama długość 28,786938 s,
  korelacja próbek 0,98, zmieniona tylko głośność. Nazwa „jingle-…” sugerowała ElevenLabs, jak `jingle-tlo`,
  `jingle-2`, `jingle-przedstawienie`.
- 17.12 (2a3ed60) to samo trafiło na main jako `STING_FILE` w `assemble_episode.py` (stopklatka po teaserze),
  a zbuforowana wstawka `ins-intro__youtube-F.mp4` (render z gałęzi z `ins-intro.json` na tym utworze) położyła go
  też pod przedstawieniem.
- 13.12 (b17414f) `assets/jingle/jingiel-koniec-startup.mp3` = wycinek 25,2–28,8 s tego samego utworu, warstwa
  `sound_layers` na planszy końcowej rolek `--anim`.

W gotowym odcinku (skan korelacji ścieżki z plikami źródłowymi):

| Czas | Muzyka | Pochodzenie |
|---|---|---|
| 0:00–0:19,5 | `tlo.mp3` pod teaserem | ElevenLabs |
| **0:19,5–~0:45** | **Jonas Blakewood „Technology Startup”** (stopklatka 1,6 s + przedstawienie, od 0,0 s utworu do ~25 s) | **Pixabay** |
| od ~0:54 | „Way Back Home”, Simon Herody, wejście odcinka, potem bez tła (`music_bed: false`) | Biblioteka audio YouTube |
| plansza końcowa | `tlo2.mp3` | ElevenLabs |

## Decyzja

1. **Allowlista w jednym miejscu:** `MUSIC_ALLOWED` w `projects/recording-library/tools/package.py`. Każdy wpis:
   ścieżka względem `assets/`, pochodzenie, data, sha256 (16 znaków). Domyślnie muzyka **generowana**
   (ElevenLabs, `MUSIC_DEFAULT = "tlo.mp3"`), Biblioteka audio YouTube (`simon-herody-way-back-home.mp3`) tylko jako zapas.
2. **Każde miejsce, z którego bierzemy muzykę, woła `require_licensed_music()`:** `music_plan` (tło i jingiel ze
   storyboardu), `assemble_episode` (`STING_FILE`, `TEASER_MUSIC`), `motion_samples` (`sound_layers`, jingiel rolki
   `--anim`). Plik spoza listy, plik z listy blokad albo plik z dozwoloną nazwą i inną treścią kończy render
   błędem `STOP muzyka: …` z powodem i listą dozwolonych plików.
3. **Pliki Pixabay usunięte** (MK: „wywal te pliki w cholerę”), nie przenoszone. `MUSIC_BLOCKED` trzyma ich nazwy
   z powodem, żeby blokada rozpoznała je, gdyby wróciły (także z przedrostkami biblioteki, np. `_tez_dobre_…`):
   - z repo (`git rm`): `assets/music/the-mountain-technology-562622.mp3`, `assets/music/verclub-technology-550887.mp3`,
     `assets/music/jonasblakewood-technology-startup-533868.mp3`, `assets/music/jingle-odcinek-startup.mp3`,
     `assets/jingle/jingiel-koniec-startup.mp3`;
   - z biblioteki `~/Repo/video-mentions/music` (poza gitem, do Kosza): `!dobre_the_mountain-technology-562622.mp3`,
     `_dobre_chyba_bylo_the_mountain-technology-562622.mp3`, `-tez_dobre_jonasblakewood-technology-startup-533868.mp3`,
     `_tez_dobre_verclub_music-technology-550887.mp3`, `alex-morgan-jingle-podcast-intro-radio-music-583250.mp3`,
     `monume-technology-570701.mp3`, `paulyudin-technology-tech-music-513016.mp3`,
     `paulyudin-tutorial-technology-182513.mp3`, `typow_jingle_atlasaudio-upbeat-corporate-578425.mp3`.
4. **Zamienniki:** `STING_FILE` wraca do `jingle-przedstawienie.mp3` (ElevenLabs, stan sprzed 13.12). Jingiel końca
   rolek `--anim` (ch-vacu-1, ch-vacu-2, ch-offers-1) → `assets/jingle/jingiel-koniec-przedstawienie.mp3`,
   wycinek 2,6–6,2 s `jingle-przedstawienie.mp3`. Do odsłuchu przez MK przy najbliższym renderze.

## Pułapki

- **Nazwa pliku nie mówi, skąd jest utwór.** `jingle-odcinek-startup.mp3` wyglądał jak nasz jingiel. Dlatego
  allowlista sprawdza treść (sha256), a nowy plik muzyki bez wpisu (pochodzenie + data) nie przejdzie.
- **Zbuforowane wstawki niosą starą muzykę.** `final/samples/ins-intro__youtube-F.mp4` w worktree montażu ma
  utwór Jonasa. Blokada sprawdza storyboard, nie gotowy plik wstawki: przed następnym odcinkiem wstawkę trzeba
  przerenderować (`package.py ins-intro`).
- „Bez Content ID” sprawdza się u źródła: Pixabay nie gwarantuje, że autor nie zgłosi utworu do Content ID.
  Bezpieczne są tylko muzyka wygenerowana na nasze konto i Biblioteka audio YouTube.

Powiązane: [rolki --anim](2026-12-13-rolki-z-animacjami-wariant-anim.md), pamięć
[`muzyka-tylko-z-allowlisty`](../memory/muzyka-tylko-z-allowlisty.md).
