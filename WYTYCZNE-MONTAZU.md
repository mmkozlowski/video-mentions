# Wytyczne montażu — gadana głowa FlowBiz

**Dla kogo:** część I dla każdego, kto montuje albo ocenia nasze filmy (agencja, montażysta,
Mateusz). Część II to załącznik techniczny — liczby i narzędzia, z których korzysta pipeline
w `projects/recording-library` i Claude.

**Czego tu NIE ma:** kolorów, fontów, logo, tonu marki i słów zakazanych. To brandbook i leży
w repo FlowBiz — wytyczne montażu tylko z niego korzystają, żeby nie było dwóch źródeł prawdy.

Zasady pochodzą z poprawek Mateusza do gotowych filmów (cytaty w nawiasach) i z pomiarów.
Każda nowa poprawka, która mówi coś ogólnego, trafia tutaj.

---

## Bramki — bez kompletu plik nie wychodzi (MK 09.12)

**Proces i tabela bramek B0–B5 dla rolki i odcinka: skill `montaz-wideo`** (`~/.claude/skills/montaz-wideo/SKILL.md`,
repo ai-memory) — ładujesz go przed pierwszym cięciem. Tu zostają reguły w szczegółach; narzędzia w
`projects/recording-library/tools/` (edge_check, qa_review, qa_independent, qa_regression, studio_publish).

---

# Część I — jak montujemy

## 1. Najważniejsza zasada: autentyczność bije gładkość

Oglądający ma uwierzyć człowiekowi, nie montażowi. Film, który wygląda na „wyprasowany”,
traci to, co ma najcenniejsze.

- **Zostają:** drobne potknięcia, powtórzenie dla podkreślenia, oddech, sekundowe
  zawahanie przed ważnym słowem.
- **Znikają:** „yyy”, długie milczenie, falstarty (zdanie zaczęte i porzucone), dyble
  (to samo zdanie powiedziane dwa razy), wycieranie twarzy, sięganie poza kadr.
- **Nie skracamy na siłę.** Długość ustępuje kompletności myśli. Jeśli trzeba skrócić —
  wycinamy całą myśl, po decyzji autora, nigdy przez mocniejsze cięcie pauz.

## 2. Cięcia — co i jak wycinamy

| Sytuacja | Co robimy |
|---|---|
| „Yyy”, „eee” — **każde zająknięcie i wypełniacz** (✅ 08.12, kategoria D) | wycinamy zawsze: „yyy”, „eee”, „uu”, „y cy”, powtórzona sylaba, zaczęte i porzucone słowo, zbitka liter. Cięcie z krótkim przenikaniem dźwięku (10–15 ms) w dołkach sygnału, w obrazie zmiana planu (zoom-cut) albo przebitka (§3). Wykrywanie niżej: „Kontrola sensu”. Rolka z choć jednym pozostawionym zająknięciem nie przechodzi do Studia |
| Cisza dłuższa niż ~0,7 s | skracamy, ale **zostaje oddech** (~0,2 s z każdej strony) — „zbyt mocno te pauzy wyciąłeś” |
| **Pauza w środku zdania** (✅ 01.12) | dłuższa niż ~0,4 s → zostaje ~0,25 s (0,12 s z każdej strony) — „w trakcie zdania wygląda, jakbym się zaciął”. Na końcu zdania pauza zostaje naturalna (do ~0,5 s). Granice z sygnału, nie z czasów Whispera — ten rozciąga słowo na całą ciszę. Na sklejce liczy się cisza z obu stron razem |
| Dubel (to samo zdanie 2–3 razy) | zostaje **ostatnie, najlepsze podejście**, w całości — nie sklejamy pół zdania z jednego dubla i pół z drugiego |
| Falstart („przez którą w ogóle… przez którą…”) | wycinamy porzucony początek; sprawdzamy na słuch, że nie zostało ani jedno słowo z niego |
| **Zająknięcie / powtórzone słowo** (✅ 01.12) | „ale nie, ale nie”, „krótko, krótko”, „za za co nie płacisz”, „czyli dyktować… czyli dyktowania” → zostaje **ostatnia, czysta próba**. **Whisper tego nie pokazuje** — skleja powtórkę w jedno rozciągnięte słowo („dyktowania” 2,2 s, „w” 1,9 s). Wykrywanie: każde słowo dłuższe niż 0,8 s i niż 0,35 s + 0,09 s/znak, w którym jest > 0,6 s mowy (nie ciszy), idzie do weryfikacji: transkrypcja wycinka w połówkach + obwiednia RMS → granice cięcia w dołkach sygnału. Narzędzie: `stutter_scan` / `SRC_CUTS` w `export_library_clips.py` (rolki 27.11) |
| Gest, wycieranie twarzy, poprawianie się | wycinamy |
| Pauza przed ważną nazwą („…i to jest Open Mercato”) | skracamy — cisza przed puentą ma trwać chwilę, nie sekundę |
| Zdanie, które „nie pasuje do obrazu” | najpierw sprawdź, czy nie mówi właśnie o tym, co widać |

**Nigdy nie tniemy w środku słowa.** Każde cięcie siedzi w ciszy między słowami. Urwane
„nie” albo „rację” na końcu zdania to błąd, nawet jeśli trwa ułamek sekundy.

### Lekcje 08–09.12 — dlaczego bramki są takie, jakie są

1. Whisper stawia koniec słowa za wcześnie — cięcia po jego znaczniku urwały „przepyta”, „wycie…”, „asyst…” (9 z 27 błędów w bazie).
2. Whisper wygładza zająknięcia — „y cy eee” i „jednym, jednym” znikały z transkryptu, więc nikt ich nie wycinał.
3. Sprawdzaliśmy tylko krawędzie pliku — urwania przy cięciach w środku rolki przechodziły bez kontroli.
4. Plansza z ceną bez daty weryfikacji się zestarzała („2FA płatne” w p1) — nikt nie wiedział, kiedy fakt był prawdą.
5. Falstarty wokół zdania z oceną (p1 „darmo… darmowe… darmowy”) — trzy kolejne starty zostawiały porzuconą próbę, bo start ustawiałem przed ostatnią próbą, nie po niej.
6. Krótki wycinek (< 2 s) albo okno zaczęte w środku słowa — Whisper dopisuje słowa z domysłu i daje fałszywe tropy; rozstrzyga dłuższy kontekst i obwiednia.
7. Kontrola, która widziała montaż, sprawdza własne założenia — dlatego B3 dostaje tylko gotowy plik.
8. Bramki obejmowały tylko rolki — odcinek 14 (ep-bom, 30.11) złożył osobny skrypt `render_episode.py` spoza standardu
   i wyszedł bez łączników rozdziałów, z urwanym startem „-mu”, „człowie…”, „czę…”, stukiem w 2:15 i czerwonym
   znacznikiem „DO SPRAWDZENIA” w kadrze (MK 09.12). Bramki B1–B3 działają teraz także dla odcinka.
9. Dołek obwiedni bywa szczeliną W ŚRODKU słowa (zwarcie przed „t”, „k”, „p”) — poprawka „do dołka” ucięła
   „procentach” i „potrzebne” (ep-bom v2, 09.12). Koniec bloku potwierdzasz transkrypcją okna ≥ 5 s kończącego się na
   krawędzi; „…” na końcu bloku = FAIL. Ciągłość w źródle nie zwalnia z kontroli, jeśli między ujęciami stoi wstawka
   albo łącznik — widz słyszy wtedy urwanie.
10. Bramka J sprawdza, czy przybliżenie jest w planie, a nie gdzie trafiło w obrazie. W ep-bom v2d (09.12) wszystkie
   przybliżenia szły w lewy górny róg (ffmpeg crop trzyma iw/ih z konfiguracji). Po każdej zmianie w filtrach obrazu
   oglądasz klatkę ze środka trzymania co najmniej trzech przybliżeń.
11. Wypełniacz w obwiedni to garb o stałym poziomie (±2 dB) przez 0,4–0,8 s między dwoma dołkami — słowo ma poziom
   zmienny. ep-bom 09.12: 15 takich „eee/yyy” przeszło przez transkrypt (Whisper przypisuje je do sąsiedniego słowa,
   które „trwa” wtedy 1–1,5 s). Odcinek puszczasz przez B2+B3 tyle razy, aż nie zgłoszą D; każdy trop sprawdzasz
   sklejką, bo modele zgłaszają też fałszywe („najciekawsza, yyy”, „zapisywać zapisywać”, „swoje, swoje” — w nagraniu
   ich nie ma).
12. Plik w `final/samples/` nigdy nie jest twardym linkiem do wyniku renderu. ep-bom 09.12: `ep-bom__youtube-AB.mp4`
   był linkiem do `out/odcinek14-AB.mp4`, `ffmpeg -y` nadpisał go w miejscu — Studio dostało nowy render przed
   B1–B3, a poprzednia wersja nie trafiła do `versions/` (przepadła). Render zapisuje przez plik tymczasowy
   i `os.replace`, do Studia plik wchodzi wyłącznie przez `studio_publish.py` (kopia + archiwum). Sprawdzenie:
   `stat -f %l final/samples/<plik>` = 1.
13. **Blok przed łącznikiem, wstawką albo jinglem kończy się końcem zdania, nie przecinkiem** (MK 10.12, v2j [0:16],
   [9:59]: „100 procent dopa… urywa”, „sławnych procent… urywa”). Całe słowo to za mało — „…procentach,” z dalszym
   „w tym podziale z Open Mercato.” brzmi jak urwane. Ucięta ostatnia sylaba bywa przez Whispera słyszana jako INNE
   pełne słowo („dopasowanie” zamiast „dopasowania”) — porównuj ostatnie słowo z transkrypcją z kontekstem.
   Bramka źródła (`episodes/odcinek14/episode14_gate.py`) łapie oba przypadki od 10.12.
   Transkrypcja okna ze ŹRÓDŁA dopowiada ucięte słowo (10.12: koniec 1790,80 w dołku „pra|cy” — źródło czytało
   „pracy.”, master „prac.”). Zweryfikowany koniec = po ostatnim dźwięku cisza ≥ 80 ms na obwiedni, a dowód
   tekstowy bierzesz z transkrypcji gotowego mastera.
14. **Test sklejki nie zwalnia z dołka** (MK 10.12, v2j [1:06] „ile metrów tkaniny i urywa nagle”): sklejka
   61,27|61,78 czytała się poprawnie, ale start 61,78 leżał na ogonie „żeby” (−24 dB). Obie krawędzie cięcia
   w dołku ≤ −40 dB, dopiero potem transkrypcja sklejki.
15. **„Zobaczcie / tutaj / na ekranie” = ekran w kadrze, sam, bez kamery w rogu** (MK 10.12, [2:44]); pauzy
   > 1 s bez akcji na ekranie skracasz do ~0,3 s. Zdanie o zeszycie, hali, telefonie → przebitka z
   `assets/broll/` (MK: „tu może być b-roll”). Nie piszesz na planszach, że coś było przygotowane przed nagraniem —
   skok w nagraniu oznaczasz planszą „X minut później” (MK 10.12, [19:07], [19:48], [20:00]).

### Korekta znaczeniowa transkryptu — PRZED cięciem (✅ 08.12)

Skaner zająknięć łapie powtórki akustyczne, ale nie przejęzyczenia znaczeniowe. Dwa przykłady, które przeszły
przez cały montaż i wyłapał je dopiero Mateusz: „bill of materials **wyboru**, wyrobu” (r2711-z8, o14-b1)
i „zmienić architekturę **informacji**, architekturę systemu” (o14-b3). Dlatego przed pierwszym cięciem:

1. **Claude czyta cały transkrypt** razem z kartą odcinka/rolki (vault `marketing/content/pipeline/`, odcinek
   w `marketing/content/youtube/`) i słowniczkiem tematu (nazwy narzędzi, terminy, liczby z karty).
2. Oznacza **każde podejrzane miejsce**: czas, co padło, co prawdopodobnie miało paść. Szuka: złego słowa zamiast
   właściwego („wyboru” → „wyrobu”), złego terminu („architektura informacji” → „systemu”), autokorekt „X… Y”,
   urwanych zdań, liczb niezgodnych z kartą (i z tym, co sam wylicza — „trzy klocki” przy czterech).
3. **Autokorekty tnie sam** — wycina pierwszą próbę (jak zająknięcie: dołek RMS, transkrypcja w połówkach).
4. **Zamiany słów i terminów, których nie da się wyciąć bez zmiany sensu**, wypisuje Mateuszowi jako listę
   **przed renderem, nie po** (rolka, czas, co padło, co miało paść, propozycja: wyciąć / dograć / zostawić).

Błąd Whispera to nie przejęzyczenie („Biel of Materials”) — przy wątpliwości odsłuch wycinka, nie zgadywanie.

### Granice słów i kontrola krawędzi — automatycznie po każdym cięciu (✅ 08.12)

Mateusz 08.12: „nie możemy tak urywać słów” — r2711-a2 kończył się na „dost…”, r2711-j3 na „robi…” i „rusza…”.
Mateusz domawia; ucinał **pipeline**: koniec zakresu liczony ze znacznika słowa Whispera (turbo kończy słowo
przed cichą końcową głoską „ć”, „p”, „m”), a nie z dźwięku.

- **Początek i koniec rolki oraz każde cięcie wypadają na granicy słowa według sygnału**: koniec słowa = moment,
  w którym obwiednia RMS trwale spada do ciszy, nie znacznik Whispera. Znacznik wskazuje tylko okolicę.
- **Koniec rolki: cisza 0,3–0,5 s z wyciszeniem.** Gdy w nagraniu jej nie ma (mówca mówił dalej), eksport
  dogrywa ją sam (`export_library_clips.export`: wyciszenie 60 ms + cisza, obraz zamrożony).
- **Kontrola automatyczna = bramka:** `tools/edge_check.py` (wołana przez `package.py --render`):
  ostatnie 80 ms mastera to cisza (< −45 dB albo 25 dB pod mową), pierwsze 20 ms w dołku (15 dB pod mową),
  transkrypcja **pierwszych i ostatnich 2 s** — ostatnie słowo kończy zdanie. FAIL = render wstrzymany, plik nie
  idzie do Studia (`tools/studio_publish.py` też go odrzuca). Sklejki w środku: ostrzeżenie do odsłuchu.
- **Każde cięcie ma zmianę planu** (§3) — także dwa cięcia blisko siebie (≥ 0,6 s).
- **Gdzie to siedzi:** rolki 27.11 i odc. 14 — `snap_edges` w `~/Youtube Projects/27-11/_robocze/export_library_clips.py`;
  stary tor (`edl.py` → `build_clips.py` → `cut.py`) — `tools/sound_edges.py` + `tail_pad` w `cut.py`. Ręcznie
  zmierzony koniec w `edl.py` (4-elementowy zakres) ma pierwszeństwo przed dociąganiem.
- **Start:** gdy wpada w ogon poprzedniego słowa — pierwsza cisza w 150 ms za nim; nigdy nie cofamy startu dalej niż
  50 ms (cofanie wciąga końcówkę poprzedniego zdania — J2 „…minucie.”, S4 „…agenta.”).

**Który model do znaczników — pomiar 08.12 (10 słów z o14-b3, r2711-z8, -a2, -j3, rzeczywisty koniec z obwiedni
i widma, potwierdzony odsłuchem przez transkrypcję wycinków):**

| Metoda | Średni błąd końca | Maks. | Uwagi |
|---|---|---|---|
| Stary pipeline (znacznik turbo w kontekście pliku) | 322 ms za wcześnie | 400 ms | cięcie +0,15 s nadal 160–250 ms w dźwięku |
| (a) turbo + word_timestamps na wycinku | 64 ms | 220 ms | raz gruby błąd −470 ms; tekst najpewniejszy |
| (b) large-v3 + wymuszone dopasowanie wav2vec2 PL (lokalnie) | 36 ms | 60 ms | ok. +2 s/wywołanie, 2,2 GB modeli; large-v3 **zgubił dwa słowa** („informacji, architekturę”) |
| (c) obwiednia RMS, −45 dB / 60 ms | 65 ms | 150 ms | samo „początek ciszy” gubi ciche „ć”/„p” po zwarciu |
| (c′) obwiednia, szum tła +20 dB (≤ −50 dB) / 120 ms | 35 ms | 70 ms | zawsze odrobinę za późno — po bezpiecznej stronie |

**Decyzja:** tekst z turbo (a), koniec cięcia z obwiedni (c) **z zachowaniem 0,3–0,45 s nagrania za początkiem
ciszy** — ciche „ć”/„p”, które samo (c) uznaje za ciszę, mieści się w tym ogonie, więc słowo zostaje całe; brak ciszy
w 0,7 s → najgłębszy dołek + dograna cisza. (b) nie wchodzi jako domyślne: dokładniejsze o ~30 ms, ale wolniejsze
i z ryzykiem zgubienia słów; zostaje opcją przy cięciu w środku ciągłej mowy (np. „potrzebne → I teraz”). Wynik
każdego cięcia i tak przechodzi bramkę `edge_check`. Ustalenie: Mateusz domawia słowa — wszystkie 10 końcówek
jest w nagraniu.

### Gdzie i dlaczego urywamy — baza błędów (✅ 08.12)

Każdy błąd cięcia, który dotarł do Mateusza albo złapała kontrola, ma wpis w
`projects/recording-library/qa/cut-errors.jsonl` (jeden błąd = jedna linia: id, wersja, gdzie — start / cięcie w środku /
koniec, kategoria A–G, czas w rolce i w źródle, ucięte i pełne słowo, kontekst, **przyczyna ustalona na nagraniu**,
poprawka, reguła, źródło — notatka MK albo detekcja). **Przed cięciem czytasz bazę; nowy błąd dopisujesz w tym samym
commicie co jego poprawkę.** Baza jest też przykładami (few-shot) dla kontroli sensu.

Przyczyny według częstości (stan 09.12, 27 wpisów):

| # | Przyczyna | Ile | Reguła i próg | Przykłady |
|---|---|---|---|---|
| 1 | **Koniec ze znacznika Whispera — za wcześnie**, bez zapasu na wybrzmienie cichej końcówki | 9 | koniec = trwały spadek obwiedni do ciszy + 0,3–0,45 s nagrania; bramka: za końcem zakresu ≤ 130 ms dźwięku przed ciszą (R1) | a8 „przepyta(ć)”, vc3 „wycie(ku)”, a2 „dost(ęp)” |
| 2 | **Zająknięcie wygładzone przez Whispera** (rozciągnięte słowo, przeciągnięte „eee” zapisane jako słowo) | 5 | `filler_scan`: słowo > 0,8 s i > 0,35 s + 0,09 s/znak z przerwą w środku; płaska obwiednia > 0,5 s; transkrypcja z podpowiedzią wypełniaczy („Yyy, eee…”) w oknach ciętych w przerwach | r2711-1 „jednym y… cy… kliknięciem”, vc3 „używa tego więcej niż… używa…”, j2 „a trzeci… eee… na” |
| 3 | **Mowa szybka — następne słowo bez pauzy**: koniec liczony od znacznika następnego słowa (Whisper wpisuje je za wcześnie albo za późno) | 3 | gdy przerwa do następnego słowa < 0,25 s — cięcie w najgłębszym dołku między słowami, nie „następne − 0,03 s”; twardy koniec `end_at` | a7 „asystent A(I)”, z8 „zamówienia” + zbitka, vc3 „szkic sy(stem)” |
| 4 | **Start ze znacznika końca poprzedniego słowa** — łapie jego ogon | 3 | start w ciszy przed nagłosem; bramka R3: start od urywka 100–200 ms + ≥ 150 ms ciszy = końcówka poprzedniego słowa | j2 „…cie | Po każdym”, a7 „…ście? | Dlaczego”, a8 „…ża | Nie pisz” |
| 5 | **Kawałek bez mowy między dwiema sklejkami** (oddech, porzucone ciche „A”) — dwa skoki obrazu w 0,3 s (G) | 2 | `drop_breath_pieces`: kawałek < 0,6 s ze szczytem < −40 dB wypada w całości | vc3 836,38, r2711-1 „A” 178,14 |
| 6 | Korekta przejęzyczenia zostawiła samo słowo-poprawkę (C) | 1 | przejęzyczenie z poprawką tniemy w całości („wyboru, wyrobu” → oba) albo zostawiamy pełne zdanie | z8 „Bill of Materials wyrobu.” |
| 7 | Falstarty przed pełną próbą — start wypadł w porzuconej próbie (E/D) | 1 | start pełnej próby: obwiednia + transkrypcja od kandydata do końca zdania (bez i z podpowiedzią wypełniaczy) — p1 miał TRZY falstarty, każdą „poprawkę” łapał qa_review | p1 „Darmowe jest… ja… Dla… Darmowe jest jak przepis” |
| 8 | Pojęcie bez wyjaśnienia (F) | 1 | etap z wyliczanki tłumaczy mowa albo plansza w tej samej scenie | j2 „pozycjonowanie” |
| 9 | Start ucina nagłos (znacznik początku za późno) | 1 | bramka R1 start: dźwięk ≥ mowa − 10 dB przed startem, bez sąsiedniego słowa ≤ 0,3 s | vc3 „(N)ie mieszaj” |
| 10 | **Nieaktualny fakt na planszy** (H) — fakt o produkcie bez daty weryfikacji | 1 | fakt o cenie, licencji, funkcji na planszy ma datę weryfikacji; przy renderze nowej wersji fakty starsze niż 14 dni idą do potwierdzenia | p1 „Enterprise (2FA, SSO) jest płatna” — 2FA już nie jest płatne (MK 09.12) |

### Kontrola sensu A–H — bramka przed Studiem (✅ 08.12, H 09.12)

Mateusz 08.12: „rolki mają przestać do mnie trafiać z błędami”. Po renderze **transkrybujesz GOTOWY plik** i sprawdzasz:

| Kat. | Co | Kto sprawdza |
|---|---|---|
| A | urwane słowo na końcu albo na cięciu | `edge_check` — master + **każde cięcie na nagraniu źródłowym** (`segments.json`), deterministycznie |
| B | urwany początek, start w środku słowa albo w ogonie poprzedniego | `edge_check` R1 start + R3 |
| C | zdanie wyrwane z kontekstu, słowo-poprawka samo | przegląd modelem (`claude -p`, tylko tekst) |
| D | zająknięcie, wypełniacz, powtórka | `filler_scan` (tropy) + transkrypcja z podpowiedzią wypełniaczy → model |
| E | fragment niezrozumiały, zbitka po sklejce | model |
| F | pojęcie bez wyjaśnienia (mowa + teksty plansz) | model |
| G | widoczne cięcie bez przykrycia | skrypt: sklejka bez zmiany planu |
| H | nieaktualny fakt na planszy (cena, licencja, płatna funkcja) | skrypt: tekst planszy z faktem bez wpisu `facts` w storyboardzie z datą weryfikacji ≤ 14 dni |

Wpis faktu w storyboardzie: `"facts": [{"text": "<fragment planszy>", "verified": "YYYY-MM-DD", "source": "<skąd>"}]`.
Datę wpisujesz dopiero po sprawdzeniu u źródła (strona producenta, repo, cennik) albo po potwierdzeniu Mateusza.

**Wyjątek D — zatwierdzone rolki (09.12):** krótki wypełniacz w rolce, którą Mateusz już zatwierdził, nie blokuje jej
wstecz — rolka zostaje bez zmian. W nowych rolkach i każdej nowej wersji D blokuje jak dotąd. Znane przypadki
(v1 „wszyscy, yyy, krótko” — 0,26 s; i1 „tooo, to jest”) są w `qa_regression.py` jako `ACCEPTED`, nie jako
fałszywe alarmy. Tak, w obu jest prawdziwe zawahanie — potwierdzone obwiednią i analizą głosu (równy dźwięczny
dźwięk bez spółgłoski), a nie tylko podpowiedzią Whispera.

**Niezależny przegląd B3** (`python3 tools/qa_independent.py <id>` → `qa/<id>.review.json`): świeży przebieg innego
modelu (opus), który nie widział montażu ani wyników B1/B2. Dostaje transkrypcję pliku końcowego z czasami, zapis
ze słuchu z podpowiedzią wypełniaczy, 2 s audio wokół każdego cięcia i klatki tuż przed i po nim, teksty plansz,
checklistę A–H i przykłady z `cut-errors.jsonl`; odpowiada jak Mateusz oglądający rolkę („notatka_mk”).

`python3 tools/qa_review.py <id>` → `qa/<id>.json` (ocena i cytat miejsca dla każdego punktu). **`studio_publish.py`
nie wypuści rolki bez `qa/<id>.json` i `qa/<id>.review.json` w całości „ok”, nowszych niż plik.** Jedyny wyjątek: ręczny wpis z powodem
(`qa_review.py <id> --override "powód"`). Test regresji na prawdziwych błędach: `python3 tools/qa_regression.py`
(pozytywy — wersje odrzucone przez MK, negatywy — zaakceptowane: a2, k1, v1, i1). **Pętla zwrotna:** każda nowa
notatka MK typu „Montaż” → wpis w `cut-errors.jsonl` + przypadek w `qa_regression.py`, w commicie z poprawką.

**Przy dublu zostaje wersja, którą wybrał autor.** Jeśli w uwagach pada „zostaw drugie”
albo „trzecie” — to jest decyzja, nie sugestia.

## 3. Przeskoki — każde cięcie musi być niewidoczne albo celowe

Wycięty fragment robi w obrazie skok twarzy. Oglądający nie może odnieść wrażenia, że coś
mu zabrano („mylący przeskok”).

- **Na każdym cięciu zmienia się plan** — lekkie przybliżenie albo oddalenie twarzy
  (punch-in). Wtedy skok wygląda jak praca kamery, nie jak dziura.
- **Gdy przeskok jest duży** (zmiana tematu, inna pozycja ciała) — **przejście**: krótki
  błysk, wstawka graficzna albo przebitka na czas sklejki.
- **Błysk tylko przy ewidentnym cięciu, nie co chwilę** (✅ 17.12, MK: „mogą być, ale tylko przy ewidentnym
  cięciu, a nie co chwilę”; wcześniej o ch-vacu-2: „nie za dużo leci tych efektów, takiego refleksu… on co chwilę
  przeskakuje, to denerwuje”). Biały błysk, belka `swipe` i pas światła `whip` wolno dać tylko na wyraźnym cięciu:
  wejście albo wyjście planszy, b-roll na pełny ekran, skok sceny. Zwykłą sklejkę maskuje zmiana planu (zoom-cut),
  a nie błysk. `package.flash_times` pilnuje tego sam: odstęp ≥ 8 s, najwyżej 3 w rolce, licząc razem z błyskami
  bazy pod `--anim` (`flashes.json`). W odcinku 16:9 obowiązuje tylko odstęp. Storyboard `"flash": false` daje
  rolkę bez błysków (ch-vacu-1/2), a `"flash": true` przywraca stare zachowanie bez odstępu i limitu, tylko jawnie.
- **Widoczne cięcie → zoom-cut albo przebitka** (✅ 08.12, MK). Najpierw zoom-cut (zmiana planu na cięciu). Gdy skok
  jest mocny albo kilka cięć leży blisko siebie (< 0,6 s) — **przebitka graficzna 1–2 s**, głos leci dalej: ciemna
  plansza marki z rysunkiem albo ikoną o tym, co Mateusz mówi (szablon `system-panel-dark-bg` z flowbiz-ads-studio),
  albo B-roll. Przebitka zawsze na temat i **bez danych klientów**. Kontrola sensu (G) zgłasza każde cięcie bez
  zmiany planu i bez planszy/przebitki.
- **Zdania z dwóch różnych miejsc nagrania nie mogą się zlewać** („mieszanina słów”).
  Po sklejce musi być słychać naturalny początek nowego zdania.
- Kilka krótkich cięć jedno po drugim czyta się jak usterka — wtedy lepiej zostawić
  dłuższy kawałek z drobnym potknięciem.

## 4. Otwarcie — pierwsze 3 sekundy

- **Odcinek YouTube otwiera treść, nie przedstawienie (✅ 21.11).** Pierwsze 15–20 s to Twój własny początek
  mówienia albo najmocniejszy fragment odcinka (zapowiedź), dopiero potem przedstawienie się (~15 s:
  „Cześć, nazywam się Mateusz Kozłowski…”, branże, moduły ze strony) i powrót do tematu. Gdy początek
  nagrania nie jest hakiem — bierzemy fragment ze środka; nie zawsze się da, wtedy decyzja per odcinek.

- **Cold open / teaser odcinka = hook z DOMKNIĘTYCH zdań (✅ 09.12).** MK o ep-bom: start od „-mu”, w 0:05
  „na to, żeby na to zamówienie…” i urwane „człowie…”. Teaser składamy z 2–3 pełnych zdań (10–20 s): pytanie albo
  napięcie, które film spłaca; każde zdanie od początku do kropki, granice w dołku RMS, pierwsze 20 ms cisza.
  Ocenia to bramka B2 (qa_review — hook) i B1 na każdym kawałku teasera.
- **Hook to ból odbiorcy, nie opis produktu.** „Kolega zrobił system z AI. Działał do
  pierwszego czyszczenia przeglądarki” bije „Open Mercato to framework”.
- **Ruch od pierwszej sekundy.** Twarz w ruchu, tekst wjeżdża — żadnej statycznej planszy.
- **Otwarcie to kadr, nie czarna plansza.** Hook leży na twarzy, nie zamiast niej.
- **Hook piszemy jak nagłówek**, nie przepisujemy słowo w słowo tego, co pada. Konkret
  (liczba, czas, kwota) wzmacnia — „40 minut dziennie” zamiast „dużo czasu”.
- **Hook mówi tylko to, co pada w nagraniu.** Żadnych dopisanych faktów („w weekend”,
  „po godzinach”), których autor nie powiedział.
- Rolka wycięta z dłuższego odcinka dostaje **kontekst na pierwszym ekranie** — bez niego
  „dobrze się słucha, ale nie wiadomo, o czym mowa”.
- **Pierwszy ekran pionu = plakat jak grafika reklamowa (✅ 13.10).** Twarz od pierwszej klatki
  (żadnej czarnej planszy), na dole: etykieta serii „AI w praktyce · w firmie”, nadtytuł
  „Case study · branża” **w jednej linii**, nagłówek z liczbą wyróżnioną miętą i pomarańczowym
  podkreśleniem, jedno zdanie dopowiedzenia. Plakat jest pełny już w 1. klatce — ona jest okładką
  rolki. Nic pełnoekranowego (przebitka, plansza) nie wchodzi, dopóki plakat stoi.
- **Hak rolki nazywa odbiorcę i jego ból (✅ 21.11).** „Zobacz, jak to wyglądało przed, a jak po” jest
  słabe — „nie wiadomo, o czym mówię i do kogo”. Dobry hak w 2 s mówi, *kto* ma oglądać i *co go boli*:
  „Przepisujesz zamówienia z Excela od klientów?”, „Stop. Ile godzin tygodniowo tracisz na ręczną robotę?”.
  Liczba tylko z tego, co pada w materiale.

## 5. Zakończenie

- **Odcinek kończy się pożegnaniem** („do zobaczenia”). Nie ucinamy w pół myśli. Jeśli
  w nagraniu go brakuje, bierzemy pożegnanie z innego nagrania, **w którym autor jest
  tak samo ubrany**.
- Rolka kończy się dużym logo i **jednym wezwaniem: bezpłatna konsultacja online** (✅ 13.10) —
  „Pokażę, jak to wygląda u Ciebie”, ✓ 30 minut ✓ bezpłatnie ✓ jeden proces, przycisk flowbiz.pl
  i wiersz „Całe case study na kanale YouTube”. **Bez numeru telefonu** (✅ 21.11) — nigdzie na planszach,
  zostaje flowbiz.pl. **Nie** „Napisz SŁOWO w komentarzu”:
  słowo bez automatu, który odsyła materiał, to obietnica bez pokrycia (było 30 różnych słów).
- Zakończenie mówi jedną rzecz do zrobienia — nie trzy.
- **Zakończenie odcinka krótkie (✅ 21.11, „końcówka jest zbyt długa”):** zaproszenie na konsultację →
  **plansza „Subskrybuj”** (logo YouTube, kanał, czerwony przycisk, dłoń klika na słowie „zasubskrybuj”,
  ~8 s) → „do zobaczenia” → plansza końcowa. Bez długich tekstów na planszach zamknięcia. Okno ekranu
  końcowego YouTube (5–20 s) mieści się w subskrypcji + pożegnaniu.

## 6. Formaty

| Format | Proporcje | Długość | Uwagi |
|---|---|---|---|
| Rolka (Reels, Shorts, TikTok) | 9:16 | 20–50 s | twarz u góry, grafika w dolnym panelu; strefy zakazane niżej |
| Reklama | 9:16 / 4:5 | 15–40 s | hook do 3 s, plansza z wezwaniem na końcu |
| Zajawka (LinkedIn, Facebook) | 4:5 | 60–100 s | link do odcinka w pierwszym komentarzu |
| Odcinek YouTube | 16:9 | 5–20 min | wzorzec `ep-8-wdrozen` — łącznik przed każdym rozdziałem, wstawki, pożegnanie (§6a) |

**Pion — jedno na raz.** Oglądający ma jedną rzecz do przeczytania naraz:

- ten sam tekst nie pojawia się dwa razy (hook + napis + karta = „chaos i natłok”),
- jedno zdanie = jedno tło, kilka zdań pokazujemy po kolei, nie na jednym slajdzie,
- nic nie zasłania głowy,
- punkty listy to **hasła** podobnej długości, nie zdania z mowy.

**Strefy zakazane w pionie** (zasłania je aplikacja): górne ~230 px, dolne ~260 px, prawa
kolumna ~130 px od połowy wysokości. Tam nie kładziemy tekstu ani wezwania.

**Kadru nie rozciągamy nigdy.** Gdy materiał nie pasuje do proporcji — przycinamy albo
dopełniamy rozmytą kopią. Spłaszczona twarz dyskwalifikuje film.

## 6a. Odcinek = wzorzec ep-8-wdrozen (✅ 09.12)

MK 09.12: „tutaj są rozdziały i wstawki i to tak zawsze ma wyglądać” (link do `ep-8-wdrozen` w Studiu) oraz
„nie widzę znowu tego podziału na te wstawki, na rozdziały, to, co już wcześniej mieliśmy. Dlaczego to przestałeś robić?”

Wzorzec: `final/samples/ep-8-wdrozen__youtube-F--with-inserts.mp4`, storyboard `packaging/storyboards/ep-8-wdrozen.json`.

1. **Kolejność:** teaser „w tym odcinku” z hookiem → jingle-sting → przedstawienie → powrót („Dobra, wracamy do tematu”)
   → treść z **łącznikiem przed KAŻDYM rozdziałem** → wstawka w środku (konsultacja) → wezwanie → Subskrybuj →
   pożegnanie → plansza końcowa.
2. **Łącznik** (3–7 s, pełny ekran) w jednej z dwóch form jak `ins-case-6…12`:
   (a) plansza „forest” — tło #071B15, bursztynowa pigułka „AI W PRAKTYCE · W FIRMIE”, miętowy nadtytuł Space Mono,
   jedno wielkie słowo z poświatą i podtytuł (package.py `beat`/`burst`);
   (b) scena — ujęcie AI z plakietką „Ujęcie wygenerowane przez AI”, tag Space Mono „PRZYKŁAD/ROZDZIAŁ N · BRANŻA”
   i duży tytuł z miętowym akcentem (package.py `broll` z `kicker`/`title`). Sceny bez danych klienta.
   Tytuł łącznika = tytuł rozdziału w opisie YouTube. Bez dogrywki głosowej łącznik ma podkład i efekt (uderzenie/whoosh).
3. **Rozdział w opisie startuje NA łączniku**, nie po nim. Pierwsze dwa („W tym odcinku”, „Wstęp”) bez łącznika.
4. **Spis Studia** (`studio-manifest`, `data/episodes/<id>.json`): pola `chapters` i `inserts` — Studio pokazuje podział.
5. **Rytm** jak „Oferty w 5 minut” (`ep-open-mercato-offers`): co 15–30 s inna forma (wstawka, schemat, przebitka,
   przybliżenie, plansza); dziura > 30 s bez zmiany formy = ostrzeżenie bramki. Wyjątek: przedstawienie kanału przed
   pierwszym łącznikiem (stała wstawka, jak ins-intro w ep-8-wdrozen). Długi ekran wypełniasz przybliżeniami na to, o czym
   MK właśnie mówi (ep-bom v2: 23 przybliżenia dołożone do 15 dziur, 09.12).
6. **Bramka (qa_review, odcinek):** liczba łączników = liczba rozdziałów poza wstępem, brak łącznika albo brak
   `chapters`/`inserts` w spisie = FAIL; dziura w rytmie > 30 s = OSTRZEŻENIE.

**Dlaczego to wypadło w odcinku 14:** odcinek składał osobny skrypt `render_episode.py` (szkic poza repo), a nie
standard odcinka (`assemble_episode.py` + storyboard), więc łączniki z `PLAN`/`TRANSITION_CARDS` w ogóle się nie
uruchomiły; zostało 8 małych napisów w rogu na 3,5 s. Żadna bramka nie porównywała plansz z listą rozdziałów —
rozdziały w opisie były, więc nic nie wyglądało na brak. Od 09.12 skrypty odcinka leżą w repo
(`projects/recording-library/episodes/odcinek14/`), docelowo odcinek powstaje ze storyboardu `packaging/storyboards/ep-bom.json`.

## 7. Wstawki, grafiki, przebitki

Wszystkie układy z klatkami i podpowiedzią, kiedy którego użyć: [`KATALOG-UKLADOW.md`](KATALOG-UKLADOW.md).

- **Rytm:** co 15–30 s inna forma — uderzenie tekstem, schemat pokazujący mechanizm,
  pasek dolny, przebitka, twarz w okienku przy planszy. Wzorzec, który Mateusz pochwalił:
  odcinek „Oferty w 5 minut” (`ep-open-mercato-offers`).
- **Wstawka pokazuje to, o czym jest mowa** — schemat, liczbę, listę — a nie ozdobnik.
- **Rolka: ekrany na cały pion zamiast samej twarzy (✅ 01.12, „wrzucaj więcej ekranów na całą stronę… żeby to było
  dynamiczne i chętnie oglądane, a nie tylko moja twarz”).** W rolce co kilka sekund pełnoekranowy ekran: to, o czym
  mowa, pokazane jak na telefonie albo w systemie — lista zadań, która przytłacza, rozmowa na Telegramie z asystentem,
  okno czatu AI, formularz w systemie, kinetyczne hasło. Cel: ok. połowa czasu rolki na ekranach, twarz wraca między
  nimi choćby na 1–2 s. Gdy mowa o narzędziu (Telegram, czat AI, system) — pokaż jego ekran, nie kartę z nazwą.
- **Rolka z ekranem systemu = ekran u góry, MK na dole (✅ 10.12, MK: „jeżeli mamy rolki przygotowane z ekranem,
  to musimy dzielić ekran góra-dół, tak żeby u góry pokazywać ekran, a na dole była moja postać”).** Zastępuje
  „ekran systemu na cały pion” z 01.12 — makiety rolek (`telegram`, `ai_chat`, `timeline`…) dalej mogą iść na cały pion,
  ale **nagranie ekranu systemu** zawsze w układzie `split` (KATALOG-UKLADOW §4):
  - ekran 1080×810 pod paskiem 190 px („Pokazuję na żywo” + temat), na całą szerokość, czytelny: przybliżenie bazowe
    1,6× i najazd 1,7–2,2× na klikany element (`packaging/split/<id>.json` → `tools/split_screen.py`, czas kamery);
  - kadr nigdy poza oknem aplikacji: bez paska adresu (ID rozszerzenia, adres IP serwera), tapety i banera nagrywarki;
    terminal z nazwami innych sesji rozmyty + podpis na ekranie (`labels`);
  - kamera 1080×820 od y = 1100, twarz cała w kadrze, ~100 px zapasu nad głową, broda nad dolnym UI Reels;
  - napisy na szwie (pas 1000–1100 px) — nie zasłaniają ani ekranu, ani twarzy; prawa krawędź i dół = strefa UI Reels;
  - kontrola M w `qa_review.py`: nagranie ekranu jako `broll` + `full` = FAIL; w każdym oknie `split` ekran ma treść,
    a w dolnej części jest twarz.
- **Standard każdej rolki (✅ 01.12 wieczór, „to są standardowe wytyczne do wszystkich rolek”):**
  - **Okładka rolki = pytanie z kontekstem rolki na pełnym kadrze (✅ 14.12, MK: „o to chodziło!”, „super klimat”;
    zastępuje pół na pół z 10.12 i wycinane głowy v4).** Klatka 0: prawdziwa klatka MK z gestem w całości (twarz,
    ubranie, pokój bez zmian), dół ~40% ciemnozielony (#071B15), duże pytanie 4–7 słów osadzone w temacie TEJ rolki
    („PŁACISZ ZA KAŻDE NOWE POLE W ERP?”, nie ogólne „ile pól potrzebujesz?”), jedno słowo miętowe, a w kadrze
    element systemu/rzeczy z rolki (formularz, etykiety, mail→oferta), który daje kontekst. Robione w Higgsfield
    (GPT Image 2.6, 9:16, high, 2k, klatka jako `image_references`, ~2 kredyty), pliki `packaging/covers/v5/<id>.png`,
    element `cover_image` w storyboardzie `--anim`; 4:5 = cała okładka na rozmytym tle. Po generacji: twarz vs klatka
    i polskie znaki w powiększeniu. Kontrola N w `qa_review.py` uznaje covers/v5.
  - **Okładka rolki z ekranem systemu = pół na pół (✅ 10.12, MK: „okładki dawaj takie, żeby było pół na pół, żeby
    było widać system, a nie tylko moją twarz”).** Klatka 0 (= okładka): u góry ostry, czytelny ekran systemu
    z kluczowego momentu rolki (wynik, panel, nowa zakładka — kadr w `packaging/covers/<id>-screen.png`, wycięty
    z nagrania ekranu w pełnej rozdzielczości, nazwy firm demo zamazane, bez paska adresu), na szwie mocny nagłówek
    3–8 słów (linia `lead` + główne słowo `main` ~12% wysokości kadru), na dole twarz od czoła do piersi (kamera
    rolki, ten sam głos). Pole `hook.poster_split` ({img, lead, main, main_first}); ikony narzędzi w pasku u góry.
    Nagłówki „typu AI” (MK 10.12), tylko z tym, co pada albo widać w filmie. Kontrola N w `qa_review.py`:
    rolka ze `split` bez ekranu systemu w górnej połowie klatki 0 albo bez twarzy w dolnej = FAIL.
  - **Okładka z ikonami narzędzi** — nad etykietą serii 1–3 kafelki z logo tego, czego używam w tym temacie
    (asystent: Telegram + Hermes + Obsidian; czaty: ChatGPT + Claude; Open Mercato; Wispr Flow). Rolka ma być
    chętniej klikana. Pole `hook.poster_logos`. Ikony widoczne od klatki 0 (okładka = klatka 0).
  - **Różne przejścia między ekranami** (✅ 13.12 katalog przejść jako opcja do odcinków: `"enters": "auto"` w storyboardzie odcinka, KATALOG-UKLADOW §2; tło 3D odrzucone) — nie jedno przenikanie w kółko: kurtyna, wjazd z boku, koło, wjazd z dołu,
    najazd, żaluzja (cykl automatyczny w `package.py`, `enter` w zdarzeniu wymusza konkretne).
  - **Mieszaj ekrany z katalogu** — linia z przystankami (`timeline`) przy wyliczeniu, okno promptu (`master_prompt`),
    słownik, historia zmian, warstwy uprawnień, moduły, schodki, logotypy, makiety rolek. Ta sama lista tekstowa
    dwa razy w rolce to sygnał, że brakuje ekranu. Twarz nie musi być widoczna cały czas.
  - **Interfejs bliski oryginałowi** — ChatGPT ciemny, z logo i polem „Zapytaj o cokolwiek”; Telegram jak w telefonie.
  - **Pada nazwa narzędzia → ekran z jego strony + logo** (zrzut strony w `packaging/brand/site-screens/<narzędzie>/`,
    `site_scroll` z przybliżeniem hasła). Ikona z ich strony, nie zgadywana.
  - **Telegram: realne przykłady z życia, pełne wiadomości** — głosówka z treścią, odpowiedź z klientem, terminem,
    przypomnieniem, przyciskami; nie dwusłowne dymki. Awatar bota = logo Hermesa. Nazw prawdziwych klientów nie
    pokazujemy — branża zamiast nazwy („klient od mebli tapicerowanych”).
    Od 05.12 (MK o J3: „podobne do tego, co mam na co dzień, z zamazanymi nazwami klientów i nazwiskami, też co ze
    sprzedażą”): układ jak prawdziwy brief z `/daily-start` (PLAN DNIA, 3 priorytety z „done:”, STOP, BLOKADA,
    DECYZJA) plus blok 💰 Sprzedaż (oferty, demo, follow-upy, leady) i rozliczenia. Nazwy firm i nazwiska w
    `<span class='tgx-x'>…</span>` (rozmycie 6 px), pod spodem zawsze ZMYŚLONY tekst, obok branża.
  - **Pokazujemy prawdziwy materiał, gdy istnieje** — np. pełny master prompt z karty rolki, nie jedno wymyślone pytanie.
  - **Bez zapowiedzi kolejnych rolek i bez próśb o słowo w komentarzu** (jak w TOP 10): „w następnej rolce…”,
    „już niedługo Wam opowiem”, „napisz w komentarzu EXCEL” wycinamy — kolejność publikacji i tak się zmienia,
    a social edukuje, nie zbiera leadów. Wyjątek tylko na wyraźną decyzję MK.
  - **Treść ilustracyjna nie zmyśla faktów o firmie Mateusza** — decyzje, cele, klienci na ekranach to przykłady
    z jego słów albo neutralne branże; żadnych wymyślonych liczb ani planów Flowbiz.
- **Kadr (✅ 01.12):** nad głową zapas jak w J3/Z1 — gdy w danym fragmencie nagrania siedzę wyżej, kadr przesuwamy
  (`CROP_FIX`). Nagranie w innym świetle (żółte) dostaje własną korektę koloru (`GRADE_FIX`), nie podbicie nasycenia.
- **Tekst nie może być za duży** — na poziomym filmie hasło ma się zmieścić w jednej
  linii z zapasem („tekst za wysoki”).
- **Przekreślenie leży na tekście**, nie obok niego.
- **Tekst nie wchodzi na twarz.** W 16:9 tekst po lewej, twarz zostaje odsłonięta.
- Tekst w dolnej części kadru (na swetrze, dłoniach) zawsze na **ciemnej karcie** —
  sam biały tekst tam przegrywa.
- **Przebitki mają wyglądać na polskie:** najpierw własne nagrania Mateusza, potem
  materiał z polskimi, europejskimi małymi firmami. Bez azjatyckich hal i postaci.
- Nazwy narzędzi i firm — z oryginalnymi logo, poprawnie zapisane (Claude, Codex,
  Open Mercato, SaaS).
- **Plansza tekstowa = dwie zrównoważone linie (✅ 21.11).** Nie trzy linie z jednym krótkim słowem
  w środku („WRACAMY / do / TEMATU”, „ILE TO / trwało / U CIEBIE?”) — „mało ładne”. Zamiast tego
  plansza kinetyczna: „Wracamy / do *tematu*”, słowa wyostrzają się w rytm mowy, jedno słowo w akcencie.
  Liczby → uderzenie z liczbą (burst), zaprzeczenie → przekreślenie (strike).
- **Zieleń akcentu (✅ 21.11): jaskrawa zieleń ze strony flowbiz.pl z poświatą** — na każdym ciemnym tle
  (plansze, napisy, podkreślenia). Ciemna, leśna zieleń tylko na białych oknach systemu (makiety), gdzie
  jasna byłaby nieczytelna. Wartości: brandbook w repo marki; w pipeline `PALETTES["F"]["accent"]` +
  `accent_glow`.
- **Systemy i moduły pokazujemy tak jak na stronie** — klocki modułów (panel B2B, produkcja, wyceny,
  magazyn, zgodność, katalog, marża) i okno systemu z kursorem. Przy przedstawieniu się i przy Open Mercato.

### Ekran w odcinku i rolce — reguły z 09.12

- **Punkt listy pojawia się, gdy o nim mówię (✅ 09.12).** MK (uwaga 457f6f3702): „tutaj niech każdy punkt pojawia
  się dopiero jak o nim mówię — resztę zamazuj”. Lista na planszy odsłaniana po kolei: punkt wyostrza się na słowie,
  od którego MK zaczyna o nim mówić, pozostałe rozmyte (blur ~9 px, krycie ~0,3). Kolejność punktów = kolejność
  w mowie. Bramka B2 „I”: lista widoczna w całości przed omówieniem = FAIL.
- **Pokazuję coś w systemie → przybliżenie na element, o którym mówię (✅ 09.12).** MK: „brakuje mi trochę
  przybliżeń, jak pokazuję coś w systemie”. Przybliżenie 1,5–2,5× na element nazwany słowem albo klikiem (wjazd
  ~0,4 s, trzymanie, wyjazd ~0,4 s), tekst w kadrze ≥ ~24 px przy 1080p. Bramka B2 „J”: ekran systemu > 4 s bez
  przybliżenia, a narracja nazywa konkretny element = OSTRZEŻENIE.
- **Odcinek ma co najmniej efekty rolki z tego samego fragmentu (✅ 09.12).** MK o ep-bom [3:43–3:56] „100 kopii
  poduszki”: w rolce B1 była animacja stosu, w odcinku goła twarz. Przed renderem odcinka przechodzisz rolki z tego
  nagrania i przenosisz ich plansze, przebitki i odsłanianie list.
- **Zero znaczników roboczych w gotowym pliku (✅ 09.12).** MK o ep-bom 3:35: czerwony „DO SPRAWDZENIA” w kadrze.
  „DO SPRAWDZENIA”, „TODO”, czerwone ramki, placeholdery są tylko w szkicu; sporne zdanie przygotowujesz jako
  przełącznik w planie (wytnij / zostaw), znacznik nie wchodzi do żadnej wersji. Bramka B2 „H” = FAIL.

## 8. Napisy

- Napisy z tego, co **faktycznie pada**, poprawione ręcznie tam, gdzie transkrypcja się
  myli (Claude, nie „cloud”; Open Mercato, nie „Mercator”).
- Gdy karta graficzna powtarza wypowiedź — napisy na ten czas znikają.

## 9. Dźwięk, obraz, tempo

- **Stuk w mikrofon/blat na krawędzi segmentu (✅ 09.12).** MK o ep-bom 2:15,87: głuche „puk” na początku ujęcia —
  w źródle cichy, po normalizacji głośny. Krawędź przesuwasz za stuk; na całym głosie filtr górnoprzepustowy ~80 Hz
  przed normalizacją. Bramka B1 (`edge_check.thumps`): w ±300 ms od krawędzi impuls o niskim ZCR (< 5 na 10 ms),
  > 15 dB nad tłem, wyrastający z ciszy i poza słowem = FAIL z [mm:ss].

- **Dźwięk:** wyrównana głośność (−14 LUFS na platformy), lekkie uwydatnienie mowy,
  bez trzasków na sklejkach.
- **Muzyka (✅ 12.10, 13.10):** krótkie, łagodne wejście na starcie (−4 dB, narasta 0,6 s — „mocno wjeżdżało”), potem **ciche tło przez cały film** (żadnej pustej ciszy),
  głośniej na planszy końcowej. Tło ok. 25 dB pod głosem i dodatkowo ściszane pod słowami — pierwsza wersja
  (~15 dB pod głosem) „zagłuszała mówienie”. Utwory z folderu Mateusza `music/` (oznaczone „dobre”).
  Tylko z biblioteki z licencją do użytku komercyjnego bez roszczeń Content ID (YouTube
  Audio Library i podobne) — inaczej YouTube obcina zasięg albo zarabia na filmie ktoś inny.
- **Muzyka tylko z allowlisty, nigdy Pixabay (✅ 18.12).** Dwa roszczenia Content ID na utwory z Pixabay:
  10.11 „The Mountain” (We Are Era Music AB, ówczesne domyślne tło) i 18.12 odcinek VacuActiv, „Technology
  Corporate Digital…” Jonasa Blakewooda, wpuszczony jako „jingiel” `jingle-odcinek-startup.mp3` (stopklatka
  i przedstawienie, 0:19,5–0:45), choć nazwa sugerowała ElevenLabs. Odtąd każdy plik muzyki (tło, jingiel,
  stopklatka, warstwy dźwięku rolek `--anim`) musi być w `MUSIC_ALLOWED` w `package.py` z pochodzeniem, datą
  i sha256, inaczej render staje z błędem `STOP muzyka`. Domyślnie muzyka generowana (ElevenLabs), Biblioteka
  audio YouTube tylko jako zapas. Pliki Pixabay usunięte; ich nazwy (the-mountain, verclub, jonasblakewood,
  jingle-odcinek-startup, jingiel-koniec-startup, paulyudin, monume, alex-morgan, atlasaudio) są w `MUSIC_BLOCKED`.
  ADR `.ai/decisions/2026-12-18-muzyka-allowlista-content-id.md`.
- **Oprawa graficzna i marka → brandbook wideo w repo marki** (jedno źródło prawdy, 13.10):
  `flowbiz-automation-unlocked/docs/brand/wideo-i-reklamy.md` + tokeny `docs/brand/brand.json`.
  Tam: paleta „forest”, typografia, etykieta serii „AI w praktyce · w firmie”, okna systemu,
  przekreślenie, pierwszy ekran i plansza końcowa. Tutaj tylko jak montujemy. Kolorów nie
  powtarzamy, żeby się nie rozjechały.
- **Kolor:** korekta „średnia” (decyzja Mateusza 12.10): kontrast +10%, nasycenie +18%, lekkie
  wyostrzenie — obraz żywszy, twarz naturalna. Tylko na nagraniu, grafiki zostają w kolorach marki.
- **Tempo mowy (✅ 12.10):** Mateusz mówi wolniej niż swobodna polszczyzna (4,2–4,9 sylaby/s wobec
  ~5,5–6). Rolki, reklamy i zajawki: **1,05×**, ton głosu bez zmian. Odcinki 16:9 zostają w 1,00× —
  ich rozdziały są już w opisach YouTube jako czasy. Mateusz zlecił noc „ze wszystkimi” bez
  wskazania wartości — wzięta rekomendacja; do korekty po obejrzeniu.
- Prośby o głośność w procentach traktujemy jako kierunek: „trochę” ≈ 2–3 dB,
  „wyraźnie” ≈ 4–6 dB. Zmiana poniżej 1 dB jest niesłyszalna.
- **Dogrywki głosu (✅ 20–21.11):** ten sam mikrofon co w odcinkach, **na kardioidę**, wejście w QuickTime
  wybrane ręcznie, mówimy do mikrofonu, nie do ekranu. Przed sesją 2 kwestie testowe i pomiar pogłosu
  (wybrzmienie po frazie ~60 ms jak w odcinkach; 130 ms = „dziwny pogłos”, do powtórki).
- **Muzyka ciągła (✅ 21.11, „musi być cały czas jak podkład”):** w rolce i shorcie jeden podkład od
  pierwszej do ostatniej sekundy — także pod hakiem i zakończeniem z dogrywki; nie urywa się na sklejkach.
- **Muzyka marki (✅ 21.11, ElevenLabs, płatny plan):** start odcinka pod „Cześć, tu Mateusz” — jingiel;
  przedstawienie się — krótki jingiel; plansze z głosem — tło deep focus; treść z kamery — dotychczasowy
  podkład. Pliki w `projects/recording-library/assets/music/`.
- **Efekty dźwiękowe (✅ 21.11):** jeden efekt na wejście planszy — uderzenie pod liczbę, whoosh pod napis
  i przebitkę, glitch pod przekreślenie, pop pod listę, powiadomienie pod czat, klik pod kliknięcie.
  Najwyżej jeden na 0,8 s, dyskretnie pod głosem; narastanie + uderzenie najwyżej 2–3 razy na odcinek.

## 10. Oznaczenia

- **Treść wygenerowana przez AI** (przebitka z generatora, syntetyczny głos) — przełącznik
  na platformie przy publikacji + znak w kadrze u góry przez pierwsze ~4 s. Montaż,
  napisy, grafiki z HTML i muzyka nie są treścią AI.
- **Reklama** ma osobne oznaczenie „materiał sponsorowany” — to inny obowiązek.

## 11. Kontrola przed oddaniem

Film idzie do oceny dopiero po tej liście:

- [ ] obejrzany w całości, ze słuchawkami
- [ ] żadnego urwanego słowa, dubla ani falstartu (sprawdzone też transkrypcją gotowego pliku)
- [ ] skaner zająknięć przepuszczony, każde podejrzane słowo sprawdzone wycinkiem (Whisper skleja powtórki)
- [ ] korekta znaczeniowa transkryptu zrobiona przed cięciem (§2), lista zamian słów poszła do Mateusza przed renderem
- [ ] `edge_check.py` zaliczony: początek, koniec i cięcia na granicy słowa, ostatnie 2 s kończą zdanie (§2)
- [ ] okładka z ikonami narzędzi, ekrany z różnymi przejściami, nazwa narzędzia = jego ekran i logo
- [ ] twarz ostra w każdym fragmencie
- [ ] obraz i dźwięk w synchronie od początku do końca
- [ ] nic nie siedzi w strefach zakazanych, nic nie zasłania twarzy
- [ ] hook i okładka mówią tylko to, co pada w nagraniu
- [ ] koniec: pożegnanie albo wezwanie, nic nie ucięte
- [ ] zmiana wpisana do historii filmu

## 12. Jak zgłaszać poprawki

Na planszy filmów (zakładka „Filmy” / http://localhost:8765): zatrzymaj film w miejscu,
które nie gra, „Wstaw czas”, opisz **co jest źle**, nie jak naprawić — np. „1:23 drugi raz
pada «dlaczego»”, „5:41 słowa się zlewają”. Każda poprawka trafia do historii zmian filmu.

## 13. Miniatury YouTube

Wzór: `~/Youtube Projects/S-10 - czym jest OM/Miniatura VS - AI-first-selection.png` (projekt w Claude Design
„Miniatura VS - AI-first”). Klimat jak w reklamach: ciemna zieleń + mięta, prawdziwa twarz, jedna myśl.

- **Układ „przed → po”:** lewa strona czerwona („dziś w firmie” — przekreślone Excel / no-code / SaaS),
  prawa zielona (rozwiązanie: karta z modułami albo wynik). Mateusz na środku, wycięty z tła, wskazuje.
- **Hasło 1–4 słowa w dwóch polach** (białe + zielone), które **dopowiada tytuł**, nie powtarza go.
  Tytuł „Zamówienie ze 100 pozycjami w 10 minut” → miniatura „KILKA DNI → 10 MIN”, nie to samo zdanie.
- **Ból albo liczba z wdrożenia bije opis** (pamięć: copy-i-hook) — „5 NAZW, 1 PRODUKT”, nie „Automatyzacja zamówień”.
- **Co najmniej dwa warianty do testu:** z twarzą i z samym wynikiem/makietą. Dane: twarz nie wygrywa
  zawsze, różnice zależą od niszy (zbiór 300 tys. filmów, Search Engine Journal).
- **Bez clickbaitu:** YouTube wybiera zwycięską miniaturę w Test & Compare po **czasie oglądania**, nie po
  kliknięciach — obietnica z miniatury musi paść w pierwszej minucie odcinka. W B2B przesada kosztuje wiarygodność.
- **Prawy dolny róg pusty** — YouTube kładzie tam czas trwania. Tekst czytelny na telefonie (miniatura ~170 px
  szerokości): najwyżej dwie linie, gruby font.
- **Odznaki narzędzi** (Open Mercato, Claude Code, Excel) z oryginalnymi logo — rozpoznawalne w wynikach wyszukiwania.
- **Zdjęcia twarzy: wyłącznie przygotowane wcześniej zdjęcia z `~/Youtube Projects/Mój ryj`** (zatwierdzone przez
  Mateusza). **Nigdy klatki wycięte z nagrania odcinka** (decyzja 02.11.2026 — szkice z klatek do „8 wdrożeń”
  odrzucone). Cały kadr generuje GPT Image przez Codex (`image_gen`)
  z referencjami: ostatnia zatwierdzona miniatura (`ep-vibecoding-szef-programuje/miniatura-final-8-*.jpg`) + zdjęcie
  z „Mój ryj”; przykład z promptami: `~/Youtube Projects/ep-8-wdrozen/szkice/gpt/`. Skład HTML z wyciętą postacią — odrzucony. Część zdjęć to generacje Gemini —
  wtedy dopisek w stopce opisu (niżej, „Oznaczanie AI”).
- Format: 1280×720 PNG/JPG < 2 MB; pion 1080×1920 jako okładka rolki.

**Przegląd kanałów (12.10.2026, 64 miniatury: Szymon Negacz, WiseConnect, Kanał Zero, Podcast Biznesowy).**
Bierzemy wyłącznie **konstrukcję** miniatur — treść części tych kanałów (spekulacje, cudze materiały) nas nie
dotyczy. Zestawienia: `~/Youtube Projects/inspiracje/miniatury-kanaly-2026-10-12/`.

Anatomia (wspólna dla wszystkich czterech):

| Element | Konstrukcja |
|---|---|
| Siatka | twarz po jednej stronie (~40–45% szerokości), tekst po drugiej (~50–55%); przy dwóch osobach — twarze przy krawędziach, tekst w środku |
| Twarz | wycięta z tła, kadr od czoła do piersi, oczy na ~35–40% wysokości, oddzielona od tła poświatą/obrysem światła; jedna wyraźna emocja albo gest (wskazanie, ręka przy brodzie) |
| Tekst | 2–4 linie, 3–8 słów, gruby bezszeryfowy (800–900), najważniejsze słowo ~12–18% wysokości kadru, ciasna interlinia |
| Wyróżnienie | 1–2 słowa na pełnym bloku w kolorze akcentu (liczba z jednostką albo słowo-klucz); albo każda linia we własnym polu (Negacz, Zero) |
| Rekwizyt | jeden, nad tekstem albo między tekstem a twarzą, ~20–25% kadru: rozpoznawalne logo, telefon, wykres, dokument |
| Tło | jeden kolor kanału + miękki gradient/winieta, ciemniejsze niż twarz i tekst |
| Znak kanału | mały, w górnym rogu, zawsze w tym samym miejscu |
| Stałość | ten sam szablon w każdym odcinku — kanał rozpoznaje się w wynikach, zanim ktoś przeczyta tekst |
| Seria | numer odcinka serii w rogu („3/5”) |

Tekst częściej **skraca tytuł** niż go dopowiada — miniatura niesie rdzeń tytułu + liczbę.

**Dla nas:** szablon jak wzór „Miniatura VS”, ale uproszczony do trzech elementów (twarz + 2–3 linie z
podświetloną liczbą + jeden rekwizyt). Lewa lista przekreśleń i karta modułów — tylko gdy to jest temat odcinka.

**Oznaczanie AI:** żaden z kanałów nie oznacza miniatur, choć część jest wyraźnie generowana lub mocno
retuszowana. Zasady YouTube dotyczą realistycznych treści **w filmie**, o miniaturach milczą
([YouTube: zmienione lub syntetyczne treści](https://support.google.com/youtube/answer/14328491)). AI Act art. 50 ust. 4
(deepfake realnej osoby) przy celu komercyjnym nie daje wyjątku „artystycznego”
([SRD Rechtsanwälte o wytycznych KE](https://www.srd-rechtsanwaelte.de/en/blog/deepfake-labelling-under-the-ai-act-what-the-new-eu-guidance-clarifies)).
Praktycznie: na miniaturze **bez znaczka**; w stopce opisu „Miniatura i część ujęć wygenerowane z pomocą AI”
— tanie, nie psuje kliknięć, zamyka ryzyko. Prawdziwe zdjęcie nie wymaga niczego.

Źródła danych: [Search Engine Journal — czy twarze pomagają](https://www.searchenginejournal.com/do-faces-help-youtube-thumbnails-heres-what-the-data-says/563944/),
[vidIQ — miniatury a CTR](https://vidiq.com/blog/post/youtube-custom-thumbnails-ctr/).

---

## Przegląd i wersje filmów — Studio (✅ 21.11)

- **Jedno miejsce na gotowe filmy:** wspólny folder poza gitem, podzielony na projekty; Studio czyta tylko stąd.
  Każdy render i każda sklejka trafiają tam same, niezależnie od gałęzi — w Studiu zawsze najświeższa wersja.
- **Nowa wersja zastępuje starą pod tym samym filmem** — uwagi i sekcja w Studiu zostają; poprzednia wersja jest
  w archiwum z informacją, z której gałęzi i kiedy powstała.
- **Do usunięcia = sekcja „odrzucone” w Studiu.** Sprzątanie (pliki odrzuconych + stare wersje) tylko na polecenie.
- Przegląd i uwagi tylko w Studiu — bez osobnych stron z podglądem.

## Baza kwestii — dogrywki Mateusza (✅ 21.11)

MK 21.11: „pamiętaj, żeby dobrze to wycinać i zbudować z tych moich tekstów bazę — może być w Studio”.
- Każda kwestia dogrywek (01–43, 44h–92, wolne wypowiedzi M1–M3 moduły i branże, F1–F4 ból abonamentu) jest osobnym
  plikiem: `tools/dubs_split.py` (okna z ciszy, przy mowie bez pauzy — granica w dołku energii, sklejki zająknięć) →
  `kwestie/<nr>.wav` + `mapa.json` z transkrypcją wyciętego pliku.
- `tools/export_lines.py` (wołany przez `export_studio.py`) publikuje bazę do wspólnego folderu: `exports/lines.json`
  + `lines/<nr>.m4a` — sekcja, tekst z listy, co słychać, gdzie użyta (wstawki, odcinki). Studio: strona **/kwestie**.
- Nowe nagranie: plik na KOŃCU `ORDER` w `dubs_ingest.py` (offsety starszych kwestii się nie zmieniają), okna do
  `TAKES_2111` (albo kolejnego słownika), `dubs_split.py <nr…>`, potem eksport. Mateusz nie mówi numerów i często mówi
  swoimi słowami — wolne wypowiedzi też wchodzą do bazy, nie wyrzucamy ich.

# Część II — załącznik techniczny

Pipeline: `projects/recording-library` (README tam). Kolejność:
`edl.py` → `build_clips.py` → `cut.py` → `package.py` (HyperFrames) → `verify.py`.

## Progi cięcia

| Parametr | Wartość | Plik |
|---|---|---|
| oddech przed pierwszym słowem klipu | 0,35 s | `build_clips.py` `PAD_HEAD` |
| margines na sklejce między dublami | 0,18 s | `PAD_SPLICE` |
| wybrzmienie po ostatnim słowie | 0,80 s | `PAD_TAIL` |
| cisza do cięcia | < −40 dB przez ≥ 0,70 s | `fillers.py` `SILENCE_DB`, `MIN_SILENCE` |
| zostaje z wyciętej ciszy | 0,20 s z każdej strony | `SILENCE_KEEP` |
| „yyy” | głos ≥ 0,5 s bez spadku o 5 dB | `MIN_FILLER`, `SYLLABLE_DIP_DB` |
| najkrótszy kawałek mowy między cięciami | 0,3 s (krócej nie tniemy) | `MIN_PIECE` |
| fade na każdej sklejce | 12 ms | `cut.py` |

**Tnij po sygnale, słowami tylko chroń.** Czasy słów z Whispera kłamią przy dublach
(słowo potrafi przykryć cały drugi dubel) i doklejają „yyy” do słowa. Granica przy dublu:
`silencedetect` na wycinku ±5 s; w EDL krotka `(od, do, dokładny_start, dokładny_koniec)`.
Sklejkę testuj, transkrybując połączone audio.

## Przeskoki

`package.py` `zooms()`: zmiana planu na każdej sklejce (`splices.json`) i co kilka zdań,
między cięciami powolny dryf; w 16:9 baza +10% (bez brzegu monitora). Błysk (`flash`)
przy wejściu planszy, z odstępem i limitem z `flash_times` (§3, MK 17.12). Duży przeskok w odcinku → przebitka albo wstawka w storyboardzie
na czas sklejki.

## Kontrola

- `verify.py` — transkrypcja gotowego pliku, pokrycie tekstu i powtórzone trigramy.
- Ostrość źródła przed EDL: `edgedetect` + `signalstats` YAVG (ostry ≈ 15–23, rozmyty ≈ 0,7–6).
- Rozjazd A/V ≤ 0,05 s; długość audio vs wideo przed muxem (`loudnorm` wydłuża ścieżkę).
- Kolorowy drobny tekst oceniaj po kompresji h.264, nie na PNG.
- `history.py <film> "zmiana" --by Mateusz|kontrola|Claude` przed każdym renderem.

## Postprodukcja

- **Głośność dogrywek:** nie `loudnorm` — kompresja (ratio 3) + stałe wzmocnienie do −16 LUFS albo −1,5 dBTP.
  `loudnorm linear=true` przy cichym nagraniu z wysokimi szczytami po cichu przechodzi w tryb dynamiczny
  z ogranicznikiem = trzask (`.ai/memory/loudnorm-po-cichu-dynamiczny.md`).
- **Shorty:** `assemble_short` skleja surowe `render.mp4` (sam głos), podkład i efekty kładzie raz na całość
  (`.ai/memory/muzyka-ciagla-w-sklejce.md`).
- **Efekty:** `package.sfx_plan` (typ planszy → plik w `assets/sfx/`, szczyt −12…−22 dBFS w surowym miksie),
  momenty z `Composition.build()` → `sfx.json` obok renderu; działa też przy `--finalize-only`.
- `ffmpeg` w pętli `while read` zjada stdin — zawsze `-nostdin`.

- obraz (✅ 12.10): `eq=contrast=1.10:saturation=1.18:brightness=0.01,unsharp=5:5:0.3` — `cut.py` `COLOR_GRADE`,
  na materiale z kamery przed grafikami; wchodzi przy ponownym cięciu (`cut.py --force`)
- dźwięk: highpass 80 Hz, −2 dB @ 250 Hz, +2,5 dB @ 3,2 kHz, kompresor, `loudnorm` −14 LUFS
- tempo (✅ 12.10): `package.py` `TEMPO_SHORT = 1.05` dla formatów innych niż `youtube` (storyboard nadpisuje
  polem `tempo`); `face_video()` robi `master-x1.05.mp4` (`setpts` + `atempo`, ton bez zmian), słowa, sklejki,
  długość klipu i liczby ze storyboardu dzielone przez tempo, `+N` zostaje czasem ekranowym
- muzyka (✅ 12.10): `package.py` `finalize()` → `mix_music()`: ścieżka −28 LUFS, wejście do 2,2 s, zejście 1 s
  do tła −10 dB, `sidechaincompress` (0,03 / 4:1) pod głosem, plansza końcowa −2 dB; utwory w
  `projects/recording-library/assets/music/` tylko z `MUSIC_ALLOWED` (✅ 18.12), domyślny `tlo.mp3` (ElevenLabs),
  storyboard nadpisuje polem `music` (plik albo `false`). Nakładanie bez renderu grafiki: `package.py <id> --finalize-only`

## Szczegóły i historia ustaleń

Pamięć `.ai/memory/` (indeks `.ai/MEMORY.md`), w szczególności: autentycznosc-bije-gladkosc,
whisper-gubi-falstarty, whisper-dokleja-yyy-do-slowa, pion-jedno-na-raz,
pion-strefy-zakazane-reels, copy-i-hook, montaz-pulapki-synchronizacji,
nigdy-nie-rozciagaj-kadru, sprawdz-ostrosc-zrodla, oznaczanie-tresci-ai.
ADR-y projektu: `projects/recording-library/ai/decisions/`.
