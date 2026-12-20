# Odcinki AI 22 i AI 23 z surówki: `rough_cut.py --master` i `segments.json` dla B1

**Data:** 2026-12-19
**Status:** ✅ wdrożone (narzędzia); odcinki czekają na odbiór MK w Studiu, odc. 23 czeka na dogrywkę tabletu (20.12)

## Problem

Nagrania z 13.12 (`bez nazwy.mov` → odc. 22, `odcinek kolejny.mov` → odc. 23) to jedno długie ujęcie 720p (56 i 46 min). Montaż
musi brać zakresy **poza kolejnością**: dogrywki z końca pliku wstawione w środek rozdziałów, podejście 32:35 zamiast 33:31,
pikanie jednego słowa. Dotychczasowa biblioteka (`build/library/<id>/master.mp4`) powstawała z klipów `clips.json` albo
z `library_cut.py`, które zakładają zakresy rosnące i nie znają pikania. Do tego B1 (`edge_check.py <id>`) dla odcinka
z mastera mówił tylko „brak segments.json — cięcia w środku niesprawdzone”: sprawdzał start i koniec, a 60 sklejek nie.

## Decyzja

1. **`tools/rough_cut.py <plan> --master <id>`**: plan w `packaging/rough-cuts/<id>.json` (`source_key` z `sources.SOURCES`,
   `ranges` w dowolnej kolejności, `beeps`, `guard_ok`) → każdy zakres kodowany osobno (kolor `cut.COLOR_GRADE`, 30 kl./s,
   PCM 48 kHz mono, fade 12 ms na krawędziach) i sklejany demuxerem concat. Wynik: `master.mp4` (podmiana jednym ruchem),
   `words.json`, `splices.json`, `recipe.json`, `mapa.json` (zakresy + opis), `segments.json`, wpis w `data/external-clips.json`.
2. **Zakres z opisem zaczynającym się od `!` nie jest przyciągany do ciszy** (`quietest`) — krawędź ustawiona ręcznie po profilu
   RMS. Uwaga: `!` wyłącza przyciąganie **obu** krawędzi, więc druga też musi być ustawiona ręcznie.
3. **Pikanie** (`"beeps": [[start, koniec, słowo]]` w czasie źródła): głos wyciszony w oknie, sinus 1 kHz −16 dB.
4. **`segments.json`** (`rough_cut.source_segments`) w formacie `edge_check.source_cuts`: plik źródła, start, koniec, sąsiednie słowa,
   słowa zakresu. Krawędź z `guard_ok` (±0,25 s) dostaje `verified_start`/`verified_end` z powodem; powód ze słowem „stuk”
   ustawia `verified_thump` (trafienie detektora stuków sprawdzone na źródle). Test: `tools/test_rough_cut_segments.py`.
5. **Zajawka na początku mastera**: pierwsze 2–3 zakresy planu to zdania na teaser; `assemble_episode.TEASERS` bierze je z osi
   renderu (0 s…), a `SKIP_GREETING` = koniec zajawki, więc po „Dobra, wracamy” odcinek rusza za nią, bez powtórki.

## Decyzje treściowe (MK 19.12) w planach

- **22:** pik „pierdolnika” (02:08); 32:35 zamiast „w pełni autonomicznie”; bez 48:01–48:41, 49:39–50:31 i rozmowy od 55:46;
  70→94 % zostaje; „4 dni → 10–15 min” wycięte, w tym miejscu plansza „Zamówienie z Excela: 4 dni → 10 min”;
  Gemini (38:34) z planszą „od pakietu Standard”.
- **23:** na antenie tylko plansza „U nas, ceny netto: audyt od ok. 6 tys. zł, pilotaż od 15 tys. zł”; wycięte „od 5 do 20”, „od 3 tysięcy”,
  „agenci od 5”, „pilotaż od 10”, „system od 15”, a do tego ceny rynkowe 29:38–31:00, „50, 60, 150 tysięcy” i „utrzymanie od tysiąca”;
  dygresja o banie za Hermesa wycięta w całości, przy taniem agencie plansza „Sprawdź regulamin swojego planu”; bez 18:37–19:05.
- **Slot tabletu (23):** rozdział „6. Jak policzyć, czy się opłaca” zaczyna się wzorem (40:16) i kończy przed „ale jest druga miara”.
  Dogrywka z 20.12 zastępuje dokładnie ten rozdział (zakresy `2418.3–2444.92` i `2453.17–2473.9` w `ai-23.json`) —
  reszta odcinka, rozdziały i wstawki zostają.

## Pułapki

- **Czasy słów Whispera na tych nagraniach są przesunięte o 0,3–0,5 s** względem dźwięku (słowo kończy się później, niż mówi
  transkrypcja). Krawędź ustawiana „po Whisperze” ucina końcówkę („wymyślać” → „temat”, „tysięcy” zostające po cięciu).
  Granice ustawiaj po profilu RMS (`splice_guard.profile`) i potwierdzaj transkrypcją wycinka źródła kończącego się na krawędzi.
- **Odsłuch B0.5 nie łapie słowa, które zostało, a miało wypaść** (np. „tysięcy” z „150 tysięcy”, „efekt.”). Po zbudowaniu
  mastera przejrzyj `words.json` na początkach zakresów (`mapa.json` → granice) i odsłuchaj podejrzane.
- `package.py --render` wstrzymuje render, gdy koniec mastera wypada w mowie (B1 na końcu) — ostatni zakres kończ w ciszy.
- **Czarny render bez dźwięku = hyperframes pominął media spoza folderu projektu.** Od wersji 0.10.52 render bez
  `--include-outside-files` nie wczytuje plików spoza projektu, a `media/face.mp4` to dowiązanie do wspólnego
  `build/library` (media_link). 19.12 render 22 wyszedł czarny i bez dźwięku, a padł dopiero na miksie muzyki
  (`[0:a] matches no streams`); snapshot tej samej kompozycji był poprawny. `package.hf()` dokłada teraz do każdego
  renderu `--include-outside-files --no-best-effort` (niewczytane media zatrzymują render), test `tools/test_hf_render_flags.py`.
- **Tytuł z interpunkcją na początku zdania** („Stanowisko · narzędzie · zł/mies. · *da się zastąpić?”) wywracał
  `Clock.at` (pusta fraza → IndexError). Poprawione w `package.py`, test `tools/test_package_clock.py`.
- **Storyboard odcinka z surówki ma czasy liczbowe — po każdej zmianie cięć przelicz go `tools/storyboard_remap.py`**
  (stara `mapa.json` → źródło → nowa mapa). Zakresy źródła nie idą po kolei (zajawka z dalszych minut stoi na początku),
  więc przeliczenie „po kolei” zrzuciło 19.12 30 plansz odcinka 22 na jedną chwilę (308,9 s) i tak poszło do renderu.
  Starą mapę kopiuj PRZED `--master`. Test `tools/test_storyboard_remap.py`.
- **Wypełniacze („yyy/eee/mmm”) w środku długich zakresów B0.5 nie widzi, a B2 zgłasza je partiami** (runda 1: 10 miejsc,
  runda 2: kolejne 10 w 22 i 16 w 23). Przed pierwszym renderem puść skan całego mastera
  `qa_review.filler_text(master, words)` (okna 8 s z podpowiedzią) i wytnij wszystko naraz — jeden render zamiast trzech.
  Miejsce wypełniacza wyznaczaj profilem RMS (płaska obwiednia ±3 dB) i testem transkrypcji sklejki: transkrypcja
  krótkiego kawałka z podpowiedzią zwraca samą podpowiedź („Eee, yyy, mmm, no, więc.”) albo pętlę — to znak, że to nie słowo.
- `assemble_episode.py`: render bywa tylko 0,3 s dłuższy niż master — pusty ogon po wstawkach END jest pomijany
  (wcześniej ffmpeg: „-to value smaller than -ss”).
- **Oś mastera dłuższa od mapy o kilka sekund (surówka VFR).** Segment cięty `-ss x -t (y−x)` dostawał obraz od
  klatki 0,033 s i całe klatki, a dźwięk dokładnie y−x; concat wstawiał w dźwięk przerwy do końca obrazu. Oś rosła
  o ~1 klatkę na sklejkę (22: +3,7 s, 23: +3,0 s), a `words.json`, plansze i rozdziały liczone z sumy zakresów
  wypadały coraz wcześniej niż mowa. Wykryło to B1: „ostatnie 2 s” z długości PCM trafiały w środek zdania
  („w 2027 roku” → „w 2000”). Poprawka w `rough_cut.build_master`: `frame_exact` (długość zakresu w pełnych
  klatkach, z dwóch granic klatki cichsza w źródle), `setpts=PTS-STARTPTS … trim=end_frame=N` i `master_drift`
  (oś ≠ suma zakresów o > 0,1 s → master nie jest podmieniany). `edge_check` liczy wycinek tekstu od osi ffprobe.
  Testy: `tools/test_rough_cut_segments.py`, `tools/test_edge_check_duration.py`.
- **Koniec ostatniego zakresu: ≥ 0,45 s ciszy po ostatnim słowie.** `assemble_episode` tnie END 0,35 s przed końcem
  mastera (bez mignięcia logo), a sprawdza koniec słowa z transkrypcji renderu. Przy rozjechanej osi problem był
  ukryty; po poprawce oś = mapa i oba odcinki stanęły na „ucina ostatnie słowo”.
- **Zakres bez „!” jest dociągany do ciszy (`quietest`) i potrafi wejść w słowo** — „Czyli to, co zawsze
  powtarzam” (23) skurczyło się do „…powta-”. Krótkie zakresy z jednym zdaniem dawaj z „!” i krawędzią z profilu RMS.
- **B2 i B3 zgłaszają wypełniacze i powtórki partiami** (22: cztery rundy). Między rundami szukaj cięcia automatem:
  pary dołków ciszy w oknie, transkrypcja sklejki, wzorzec „ma zostać / ma zniknąć” — szybciej niż ręczne próby.
  Zgłoszenia nie do odtworzenia na gotowym pliku (transkrypcja okna 6 s) idą do raportu „do odsłuchu MK”.
- **Whisper w pełnym kontekście połyka „eee”, w krótkim oknie (≤ 1,5 s) je słyszy** (23, 20.12: „AI, nie definiuje”
  bez śladu wypełniacza, a ten sam fragment sam = „Eee, nie”). Wypełniacz w profilu RMS to płaska obwiednia −11…−25 dB
  przez 0,4–0,9 s, często PO pauzie, a nie przed nią — przy „zużycie, eee, serwer” pierwsze cięcie trafiło w ciszę
  przed „eee” i ucięło „-cie”. Kolejność: profil RMS → transkrypcja samego podejrzanego bloku → dopiero para cięć.
  Okno < 0,6 s Whisper zapętla („maxmaxmax…”), więc go nie interpretuj.
- **Retencja usuwa wstawki z worktree** (niedziela 04:30, reguła `worktree-dup`: plik o rozmiarze jak w Studiu).
  20.12 zniknęły `ins-mid/ins-outro/ins-yt-sub` i `assemble_episode` padł na `ffprobe`. Poprawka:
  `assemble_episode.insert_file()` — wstawka z worktree, a gdy jej nie ma, ze wspólnego folderu Studia
  (`tools/test_assemble_insert_file.py`). Pamięć: `.ai/memory/retencja-kasuje-wstawki-z-worktree.md`.
- **Przegląd płaskich bloków zamiast gaszenia partii B2/B3** (23, 20.12): w każdym zakresie mastera szukaj płaskiej
  obwiedni ≥ 0,3 s (stały poziom > −33 dB), transkrybuj sam blok, potem porównaj kontekst z blokiem i bez. Uwaga na
  fałszywe trafienia: „AI” wymawiane „ej-aj” i przeciągnięte „więc” też są płaskie — cięcie, po którym zostaje okruch
  słowa < 0,2 s (23: „W…” z „Więc”), to błąd; po każdym `split` sprawdź zakresy krótsze niż 0,6 s.
- **Falstart przed łącznikiem rozdziału**: kotwica rozdziału w storyboardzie wskazuje pierwsze słowa rozdziału — po
  wycięciu falstartu („Czyli jednorazowo…” + 5,5 s ciszy cyfrowej) zmień kotwicę, inaczej `assemble_episode` nie znajdzie
  rozdziału.
- **Koniec zakresu: transkrypcja, nie znaczniki Whispera ani detektor stuków** (22, 20.12): Whisper potrafi przesunąć
  słowa o ~0,3 s („zapomina” kończył u niego na 2379,47, a „Dane” stało na ciszy). Końcówka „-na” po krótkiej przerwie
  wyglądała w B1 jak stuk, więc cofnąłem koniec i wyszło „zapraszają”. Rozstrzyga porównanie transkrypcji do końca
  zakresu z transkrypcją do początku ciszy. Zweryfikowany stuk zapisuj w `guard_ok` z powodem zawierającym słowo „stuk”,
  wtedy `rough_cut` ustawia `verified_thump`.
- **B3 myli oś pliku z wstawkami z osią mastera** (23 r10): zgłosił „plansze 80–440 s przed zdaniem”, ale każda plansza
  trafiała w swoje zdanie. Takie zarzuty sprawdzaj na `build/work/final-words/<id>.json` (oś renderu = oś mastera),
  zanim zaczniesz grzebać w remapie.

Powiązane: [[2026-12-17-broll-we-wspolnym-folderze-guard-storyboardow]] (projects/recording-library/ai/decisions),
skill `montaz-wideo` (bramki B0–B5).
