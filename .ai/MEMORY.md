# Index pamięci — video-mentions (.ai/memory)

Wiedza **cross-project** o produkcji wideo reklamowego. Zasady montażu zebrane dla ludzi:
[`WYTYCZNE-MONTAZU.md`](../WYTYCZNE-MONTAZU.md) — nowa ogólna poprawka Mateusza trafia też tam. Rzeczy specyficzne dla
jednego klienta/produktu leżą w `projects/<nazwa>/ai/`, nie tutaj.

- [Przejścia plansz: pułapki](memory/przejscia-enter-pulapki.md) — `count_dur` ≠ `dur`, `xPercent` belki liczy się od własnej szerokości, master z dowiązanej biblioteki bywa starszy niż edl
- [Higgsfield MCP: limity](memory/higgsfield-mcp-limity.md) — trial „unlimited" nie działa przez MCP (liczą się tylko kredyty); `veo3_1_lite` wymusza 8 s przy start+end frame; polski TTS tylko przez `text2speech_v2`/elevenlabs
- [Pipeline montażu](memory/pipeline-montazu.md) — kredyty wyłącznie na generacje, cały montaż lokalnie za darmo; zmiana copy nie kosztuje ani kredyta
- [Copy i hook](memory/copy-i-hook.md) — ból odbiorcy bije opis produktu, ruch w 1. s bije treść; narracja kupuje sustain kosztem hooka
- [Ekran produktu z HTML](memory/ekran-produktu-hyperframes.md) — UI renderujemy przez HyperFrames, nie modelem wideo; cztery rzeczy, które odrzuca `hyperframes check`
- [Format POV „nagrane telefonem"](memory/format-pov-nagrane-telefonem.md) — ekran laptopa filmowany telefonem symulujemy w HTML; sprzedaje go geometria kadru i celowa utrata jakości, `hyperframes check` tego formatu nie przepuszcza i tak ma być
- [Oznaczanie treści AI](memory/oznaczanie-tresci-ai.md) — od 2026-08-02 art. 50 ust. 4 AI Act; materiał z Higgsfielda nie ma C2PA, więc platformy nie oznaczą spotu automatycznie — przełącznik trzeba włączyć ręcznie
- [Lektor i muzyka](memory/audio-lektor-muzyka.md) — nie generuj fraz osobno (dryf barwy); podkłady mają ciche intro, trzeba startować od najgłośniejszego fragmentu
- [Wymowa PPWR u lektora](memory/wymowa-ppwr-lektor.md) — Callum połyka „wu”; Whisper tego nie wykrywa; wymowę wybiera ucho Mateusza na stronie z próbkami, przed renderem

- [Lip-sync AI po polsku nie działa](memory/lipsync-ai-nie-dziala-pl.md) — trzy podejścia, ~80 kredytów, wszystkie odrzucone; twarz mówiąca tylko z prawdziwego nagrania
- [Montaż: pułapki synchronizacji](memory/montaz-pulapki-synchronizacji.md) — `-c copy` tnie po klatkach kluczowych, ujęcie restartuje się po przebitce, `loudnorm` wydłuża ścieżkę, napisy z ciszy zamiast z treści
- [Shorty z telefonu: sześć pułapek](memory/shorty-z-telefonu-pulapki.md) — rotacja pionu siedzi w metadanych; próg ciszy per plik i zmierzony; 1,8 s wiatru to nie cisza; ffmpeg z Homebrew nie ma `libass` ani `drawtext`; nakładka dłuższa od materiału rozciąga obraz; dziura w numeracji `IMG_` to jedyny sygnał brakującego pliku
- [Autentyczność bije gładkość](memory/autentycznosc-bije-gladkosc.md) — przy własnym nagraniu potknięcia i oddechy zostają; próg cięcia pauz 1,10 s, nie 0,30 s; otwarcie i finał to kadr, nie czarna plansza; długość ustępuje kompletności dowodu
- [Opis do rolki: krótko i na luzie](memory/opis-do-rolki-pisz-krotko-i-na-luzie.md) — zaczynaj od dwóch zdań; pointa potrzebuje własnej linii; żadnej listy tego, co widać w materiale; zdanie o niedoskonałości zostaje zawsze
- [Prośby o głośność tłumacz na decybele](memory/prosby-o-glosnosc-tlumacz-na-decybele.md) — „ścisz o 2 %" to −0,18 dB, czyli poniżej progu słyszalności; procent = kierunek, nie mnożnik; raportuj w dB
- [Morf z pary zdjęć](memory/morf-z-pary-zdjec.md) — transformację przed/po rób jako `start_image` + `end_image` z PRAWDZIWEJ pary; `minimax_h3` 2K za 10 kr; poziomego wyniku nie przycinaj do 9:16
- [Hook messengerowy](memory/hook-messenger.md) — rozmowa na telefonie daje ból i ruch w klatce zerowej naraz; czat od 200 px, dolny odstęp 190 px, wariant `-chat` jako ujęcie
- [Dźwięk krótszy niż obraz](memory/dzwiek-krotszy-niz-obraz.md) — render obrazu i dźwięku w JEDNYM wywołaniu ffmpeg przy 26 wejściach obcina ścieżkę; `loudnorm` podnosi sample rate do 96 kHz; metadane kłamią, mierz zdekodowaną długość
- [Nigdy nie rozciągaj kadru](memory/nigdy-nie-rozciagaj-kadru.md) — `scale=W:H` na innych proporcjach deformuje; blur-fill albo czysty crop
- [Whisper zapętla się na długim pliku](memory/whisper-dlugi-plik-petla.md) — > 20 min: `--condition-on-previous-text False --hallucination-silence-threshold 2` od razu; pętla nie zmienia kodu wyjścia
- [Nagranie z promptera nie trzyma się tekstu](memory/nagranie-z-promptera-nie-trzyma-sie-tekstu.md) — dubel z transkrypcji, scenariusz tylko identyfikuje; poprawki liczb na nagraniu są celowe
- [Whisper gubi falstarty](memory/whisper-gubi-falstarty.md) — przy powtórkach dubla czasy słów kłamią; sklejka po ciszy w sygnale, kontrola transkrypcją gotowego klipu; słowo potrafi przykryć cały drugi dubel

- [Veo i Nano Banana przez Gemini API](memory/veo-gemini-api.md) — kadr → ożywienie; klucz `GEMINI_API=`, JPEG zamiast PNG, „jeden kadr” bywa tryptykiem, image-to-video 4–5 min
- [Pion: strefy zakazane Reels](memory/pion-strefy-zakazane-reels.md) — góra ~230, prawa ~130, dół ~260 px; wszystko u góry wchodzi po hooku
- [Miniatury bez obcych skilli](memory/miniatury-bez-obcych-skilli.md) — żadnych skilli „noname”; dane z sieci + własne wytyczne (§13) + wzory Mateusza; od kanałów tylko konstrukcja
- [Media: jedna kopia, retencja](memory/media-jedna-kopia-retencja.md) — `build/library` NIE jest odtwarzalny (surówek już nie ma); jedna kopia w ~/Media/flowbiz-wideo, worktree linkują (`media_link.py`); wersje max 2, finały YT w `masters/`, `media_retention.py`
- [Studio czyta spis po eksporcie](memory/studio-czyta-spis-po-eksporcie.md) — od 10.12 render NIE eksportuje sam (`STUDIO_AUTO_EXPORT=0`); do Studia jawnie: `studio_publish.py` / `export_studio.py` / `--export-studio`
- [Eksport Studia z sumy wejść](memory/eksport-studia-z-sumy-wejsc.md) — od 10.12 eksport scala; przebudowa od zera (`--prune`) nadal = suma wejść + próba na kopii
- [Eksport Studia z worktree kasuje karty](memory/eksport-studia-z-worktree-kasuje-karty.md) — do 10.12 nadpisywał; teraz scala, bezpiecznik >10% (kod 3), `.bak`, odrzucony wariant bazowy nie usuwa karty
- [Korekta znaczeniowa transkryptu](memory/korekta-znaczeniowa-transkryptu.md) — przed cięciem transkrypt + karta odcinka: „wyboru”→„wyrobu”, „architektura informacji”→„systemu”; autokorekty tnij sam, zamiany słów listą do MK przed renderem
- [Baza błędów cięcia](memory/baza-bledow-ciecia.md) — `qa/cut-errors.jsonl`: czytaj przed cięciem, każdy nowy błąd w commicie z poprawką; `qa_review` A–G bramką w `studio_publish`; FAIL weryfikuj na nagraniu, nie luzuj progu
- [Whisper na krótkim wycinku zmyśla](memory/whisper-krotki-wycinek-zmysla-slowa.md) — wycinek < 2 s / okno od środka słowa dopisuje słowa; granica z obwiedni, porównuj dwa dłuższe okna
- [Znaczniki Whispera ucinają końcówki](memory/whisper-znaczniki-ucinaja-koncowki.md) — turbo kończy słowo przed „ć/p/m”; koniec cięcia z obwiedni RMS, bramka `edge_check.py` w `package.py --render`
- [Historia zmian per film](memory/historia-zmian-per-film.md) — każda poprawka (też z kontroli i zmian stylu) → tools/history.py przed renderem; galeria pokazuje ją pod filmem
- [Pion: jedno na raz](memory/pion-jedno-na-raz.md) — jedno zdanie = jedno tło, zdania po kolei, hook z grafiką i jako nagłówek, nic na głowie, tylko paleta A
- [Whisper dokleja „yyy” do słowa](memory/whisper-dokleja-yyy-do-slowa.md) — „yyy” i cisza w środku słowa: wykrywaj w audio (fillers.py); tnij tylko po sygnale, słowa chronią; pauzy zostawiaj ~0,4 s (za mocne cięcie = skarga)
- [Sprawdź ostrość źródła](memory/sprawdz-ostrosc-zrodla.md) — surówka z kanału bywa rozmyta przez kilka minut (twarde cięcie); pomiar edgedetect przed EDL, szukaj dogrywki/czystej wersji
- [iPhone HDR psuje render](memory/iphone-hdr-psuje-render.md) — HLG z telefonu przełącza HyperFrames na HDR całego klipu (wolno, wyprane kolory); avconvert → SDR
- [Grafiki reklamowe z twarzą Mateusza (do zrobienia)](memory/grafiki-reklamowe-z-twarza-mateusza.md) — zdjęcia z miniatur YT, różne nagłówki pod konwersję na kontakt w automatyzacjach, nie tylko treść nagrań
- [Reklamy graficzne: wzór SellWise](memory/reklamy-graficzne-wzor-sellwise.md) — jedna myśl, nagłówek 2 grubości z frazą w ramce, prawdziwy człowiek z rolą, jeden przycisk; seria z ikonami była „chaotyczna”
- [Higgsfield: generacja przebitek](memory/higgsfield-generacja-przebitek.md) — GPT Image 2.5 + Kling 3.0 Pro 5 s (8,75 kr.); partie po 4 (429), declined_preset_id, normalizacja 1920×1080
- [HyperFrames wymaga Node 22](memory/hyperframes-wymaga-node-22.md) — domyślny nvm to 20; PATH na v22.22.2 w skrypcie, nie globalnie

- [Wstawki: alfa zamiast green screena](memory/wstawki-alfa-nie-green-screen.md) — key zawsze zostawia zielony rant na krawędziach liter; `ALPHA=1`, kodek qtrle (~9× mniejszy od ProRes), podkładki chromakeya wtedy wyłączone

- [Wstawki: układ lewy domyślny](memory/wstawki-uklad-lewy-domyslny.md) — scena tekstowa w dwóch wariantach; wyśrodkowany zakrywa twarz mówiącego, lewy idzie do montażu
- [Wstawki: karta, scrim czy poświata](memory/wstawki-czytelnosc-scrim-halo-karta.md) — tekst w dolnej tercji zawsze dostaje kartę; poświata rozmywa krawędzie i przy karcie jest zbędna
- [Wstawki: rozdzielczość pod projekt montażowy](memory/wstawki-rozdzielczosc-pod-projekt.md) — 1920x1080 na płótnie 720p pokazuje środkowe 66 %; renderuj W/H pod projekt

- [Nasycony kolor tekstu na materiale](memory/tekst-nasycony-kolor-na-materiale.md) — h.264 4:2:0 zabija krawędź bursztynu; mały kolorowy tekst na ciemną pigułkę, weryfikuj PO kompresji nie na PNG
- [HyperFrames check: zasłanianie](memory/hyperframes-check-zaslanianie.md) — `data-layout-allow-occlusion` tylko na zasłanianym tekście, nie na nakładce i bez dziedziczenia; scrim ≥ 0,6 krycia to zasłonięcie
- [Poprawki napisów globalne psują kotwice](memory/poprawki-napisow-globalne-psuja-kotwice.md) — słownik działa wszędzie; kontekst „poprzednie|słowo”
- [Ekran produktu: nagranie z kursorem](memory/ekran-produktu-nagranie-z-kursorem.md) — gdy jest prototyp, nagraj prawdziwą pracę w dwóch oknach z kursorem (Playwright); zrzuty z najazdem odbierane są jako „slajdy”
- [Ilustracja AI ożywiona w Kling](memory/ilustracja-ai-ozywiona-kling.md) — Kling 3.0 Pro ożywia płaską ilustrację bez psucia napisów (8/8), jeśli prompt nazywa konkretny ruch; stopklatka z najazdem to nie animacja

- [loudnorm po cichu dynamiczny](memory/loudnorm-po-cichu-dynamiczny.md) — linear=true przechodzi w dynamiczny z ogranicznikiem, gdy szczyty nie pozwalają; trzask na sylabach; sprawdzaj normalization_type
- [ffmpeg: wspólne wejście zjada RAM](memory/ffmpeg-wspolne-wejscie-zjada-ram.md) — wiele trim z jednego wejścia + concat w innej kolejności = 35 GB i restart Maca; osobne wejścia -ss/-to, rendery po jednym, nice + taskpolicy
- [Muzyka ciągła w sklejce](memory/muzyka-ciagla-w-sklejce.md) — sklejaj surowe rendery, podkład i efekty kładź raz na całość (assemble_short)
- [Muzyka tylko z allowlisty](memory/muzyka-tylko-z-allowlisty.md) — Content ID: 10.11 The Mountain, 18.12 Jonas Blakewood ukryty jako „jingiel”; tylko MUSIC_ALLOWED (ElevenLabs, zapas: Biblioteka YouTube), sha256 sprawdza treść

- [Kotwice sklejki odcinków](memory/kotwice-sklejki-odcinkow.md) — before: = ostatnie wystąpienie, first: = pierwsze, word: łapie przecinki; cache transkrypcji renderu musi być nowszy niż render
- [virality_predictor w procesie shortów](memory/virality-predictor-w-procesie-shortow.md) — darmowy na planie plus (0 kredytów), max 16 s, 2 równolegle; grafiki/przebitki podbijają korę wzrokową, mikro-ruch w intro nie rejestruje się (próbkowanie ~1 fps); porównuj wersje, nie czytaj pojedynczej liczby
- [ffmpeg: atempo w jednym grafie z setpts nie działa](memory/ffmpeg-atempo-w-jednym-grafie.md) — ffmpeg 8.1 po cichu gubi atempo, gdy w tym samym filter_complex jest setpts na wideo; tempo zmieniaj dwoma przebiegami + mux
- [Shorty studyjne vs reelsy IG](memory/shorty-studyjne-vs-reelsy-ig.md) — dwa reżimy pionowych shortów: telefon = autentyczność (Poppins, potknięcia zostają), studio = polish i brand odcinka (DM Sans, punch-iny, pionowe przebudowy plansz); nie przenosić reguł między nimi
- [Studio czyta z worktree, nie z ~/Repo](memory/render-studio-czyta-z-worktree.md) — STUDIO_SOURCE_VIDEO_MENTIONS; symlinki build/final + ignorowane assety; nieudany render udawał nowy
- [Pętla muzyki kładzie planszę na wyciszeniu](memory/muzyka-petla-plansza-na-wyciszeniu.md) — po zmianie długości odcinka mierz planszę; `musicOffset` w storyboardzie
- [HyperFrames check: zasłanianie](memory/hyperframes-check-zaslanianie.md) — `data-layout-allow-occlusion` tylko na zasłanianym tekście, bez dziedziczenia; `content_overlap` (stos kart, zdania pod maską) wymaga osobnego `allow-overlap`; scrim ≥ 0,6 krycia to zasłonięcie

## Decyzje (ADR)

- [Ekran produktu z HTML zamiast nagrań i generacji](decisions/2026-07-30-ekran-produktu-z-html.md) — 2026-07-30
- [Oznaczanie treści AI — trzy warstwy, znak tylko na starcie](decisions/2026-08-02-oznaczanie-tresci-ai.md) — 2026-08-02
- [Kampania „całe Studio AI" (ADR projektowy)](../projects/adresflow/ai/decisions/2026-09-01-kampania-cale-studio-ai.md) — 2026-09-01
- [Pipeline shortów z telefonu (ADR projektowy)](../projects/shorts%20IG/ai/decisions/2026-08-19-pipeline-shortow-z-telefonu.md) — 2026-08-19
- [Baza klipów z sesji nagraniowej (ADR projektowy)](../projects/recording-library/ai/decisions/2026-10-08-baza-klipow-z-sesji-nagraniowej.md) — 2026-10-08
- [Opakowanie klipów: 3 formaty × 2 palety (ADR projektowy)](../projects/recording-library/ai/decisions/2026-10-09-opakowanie-klipow-trzy-formaty-dwie-palety.md) — 2026-10-09
- [Ustalenia z 12.10: postprodukcja, panel, miniatury](decisions/2026-10-12-ustalenia-dnia-postprodukcja-panel-miniatury.md) — 2026-10-12
- [Podział wiedzy: montaż tutaj, marka w FlowBiz, panel w studiu](decisions/2026-10-12-podzial-wiedzy-montaz-marka-panel.md) — 2026-10-12
- [Starsze odcinki kanału w bibliotece (ADR projektowy)](../projects/recording-library/ai/decisions/2026-10-11-starsze-odcinki-kanalu.md) — 2026-10-11
- [Poprawki ze Studia 02.11: kontekst w składance, muzyka, lista 4 punktów (ADR projektowy)](../projects/recording-library/ai/decisions/2026-11-02-poprawki-studia-02-11.md) — 2026-11-02
- [Marka wideo w repo marki](memory/marka-wideo-w-repo-marki.md) — kolory i elementy z flowbiz-automation-unlocked/docs/brand, nie z wytycznych
- [Ujęcia AI: zwykłe, nie kinowe](memory/ujecia-ai-zwykle-nie-kinowe.md) — styl „zdjęcie z telefonu”, polskie realia, bez konkretnych miast (AI je zmyśla), sceny z problemów z vaulta
- [Miniatura: napis składamy sami](memory/miniatura-napis-skladamy-sami.md) — generator rysuje własny krój; napis w Plus Jakarta 800 w HTML
- [Cięcie wstawek po renderze, nie po surówce](memory/ciecie-wstawek-po-renderze-nie-po-surowce.md) — koniec zdania z transkrypcji gotowego pliku; czasy z surówki przesunięte o 0,5–1,5 s, „np.” to nie kropka
- [Gwiazdka w storyboardzie](memory/storyboard-gwiazdka-wyroznia-slowo.md) — `*` wyróżnia od słowa; para `*…*` zostawia dosłowną gwiazdkę
- [Wstawki „sam głos” — pułapki](memory/wstawki-sam-glos-pulapki.md) — tło pod b-rollem, panel w pionie, END nie przed ostatnim słowem; przegląd `review_episode.py`
- [Stoper w pionie z alfą zasłania twarz](memory/stoper-pion-alfa-zaslania-twarz.md) — lewa tercja tylko w 16x9-alpha; w rolce stoper idzie jako pełny ekran MP4
- [Grafiki GPT: bez tekstu, dopełnij górę](memory/grafiki-gpt-bez-tekstu-dopelnij-gore.md) — tekst w HTML; 2:3 → 9:16 przez pad, nie crop; to treść AI → znak + przełącznik
- [Baza kwestii dogrywek](memory/baza-kwestii-dogrywek.md) — nowe nagranie na końcu ORDER, dołek energii przy mowie bez pauzy, /kwestie w Studiu
- [Ekrany systemu w wyglądzie Open Mercato](memory/ekrany-systemu-wyglad-open-mercato.md) — panel/import/etykiety/katalog przez `om_screens.py`, nie karty; „nie mogą wyglądać jak zabawka”
- [Klikane makiety — kit HyperFrames](memory/makiety-klikane-kit-hyperframes.md) — Excel przed / OM po na `animations/doram/shared`; flex zgniata kody kreskowe, offsetLeft nie widzi transformu, PiP x1354–1872 y740–1032
- [Wklejanie animacji na gotowy finał](memory/wklejanie-animacji-na-gotowy-final.md) — twarz z master.mp4, offset z korelacji audio, 12 Mb/s pod YouTube
- [Lista 4 punktów i karta tematu w pionie](memory/lista-4-punkty-i-karta-tematu-w-pionie.md) — panel 500 px ucinał 4. punkt (`dense`); karta tematu chowała napisy (`captions_over_topic`)
- [Pauza w zdaniu = zacięcie](memory/pauza-w-zdaniu-to-zaciecie.md) — > 0,4 s w środku zdania skracaj do ~0,25 s z sygnału; koniec zdania zostaje; słowa ze startem w ciszy do następnego kawałka
- [Whisper skleja zająknięcia](memory/whisper-skleja-zajakniecia.md) — powtórki i falstarty znikają w jednym długim słowie; łap po długości i wycinku
- [Wypełniacz rozstrzyga analiza głosu](memory/wypelniacz-rozstrzyga-analiza-glosu.md) — „yyy” z podpowiedzią Whispera sprawdzaj f0/ZCR i testem wycięcia; prawdziwe w zatwierdzonej rolce = wyjątek D, nie zmiana progu
- [Bramka miniatur thumb_check](memory/bramka-miniatur-thumb-check.md) — <nazwa>.check.json z PASS (python3.13) albo miniatura nie idzie dalej; podglad.html tylko z thumb_preview.py; M4/M6 okiem
- [Składacz miniatur w repo](memory/skladacz-miniatur-w-repo.md) — tools/thumbnail_compose.py (2 linie przy M4); compose_v3.py w _miniatury to wrapper na ~/Repo/video-mentions — po zmianie pull w głównym folderze
- [Wariant --anim dziedziczy bramki oryginału](memory/anim-dziedziczy-bramki-oryginalu.md) — rolki sprzed 08.12 bez B2/B3; najpierw poprawka cięć, potem animacje
- [HyperFrames pomija symlinkowane media](memory/hyperframes-symlinki-poza-projektem.md) — render bez głosu/czarny; od 19.12 package.hf() dokłada --include-outside-files --no-best-effort
- [Whisper za wcześnie na surówkach 13.12](memory/whisper-przesuniecie-krawedzi-surowki.md) — krawędzie po RMS + test transkrypcji wycinka; po --master przejrzyj words.json na granicach
- [Storyboard: przelicz po zmianie cięć](memory/storyboard-remap-po-zmianie-ciec.md) — tools/storyboard_remap.py ze starą mapą sprzed --master; „po kolei” zrzuca plansze w jedno miejsce
- [Oś mastera = suma zakresów](memory/master-vfr-dryf-osi.md) — surówka VFR dawała +3 s dryfu plansz; master_drift w rough_cut, B1 po --master
- [Retencja kasuje wstawki z worktree](memory/retencja-kasuje-wstawki-z-worktree.md) — niedziela 04:30 znikają ins-mid/outro/yt-sub; assemble_episode.insert_file sięga do wspólnego folderu
