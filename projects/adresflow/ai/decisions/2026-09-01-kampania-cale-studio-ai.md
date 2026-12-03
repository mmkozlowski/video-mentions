# Kampania „całe Studio AI" — transformacja pary zdjęć zamiast ujęć aktorskich

**Data:** 2026-09-01
**Status:** ✅ wdrożone (spoty 15–19 w `final/`)

Rozszerza: [`2026-07-30-reklamy-higgsfield-rzut-3d.md`](2026-07-30-reklamy-higgsfield-rzut-3d.md),
[`2026-07-30-reklamy-kw-wycena-oferta.md`](2026-07-30-reklamy-kw-wycena-oferta.md).

## Problem

Biblioteka 14 spotów była przechylona na **rzut 3D** — pięć spotów (02, 06–09)
sprzedawało jedno narzędzie, a AdresFlow ma ich dziesięć. Właściciel dostarczył
sześć scenariuszy (pięć filmów + bonus) z jednym wspólnym celem: reklamować
całe Studio AI, nie sam rzut. Dołożył też pomysł otwarcia spotu **rozmową
w komunikatorze** — „kiedy będzie moja oferta?" / „potrzebuję 2–3 dni".

Scenariusze zakładały bibliotekę referencyjną, której nie mieliśmy (pakiety
A–H: 10 par przed/po z jednej nieruchomości, zdjęcie biznesowe, ortofotomapa).

## Diagnoza — co naprawdę było w `assets/`

| Pakiet ze scenariusza | Stan faktyczny |
|---|---|
| A — Home Staging, 10 par | **4 pary**, ten sam kadr, z co najmniej dwóch mieszkań |
| B — Wirtualny remont | 1 para (pusty pokój → urządzony) |
| C — Pusty pokój | **brak pary** — `puste.jpeg` i `pusty_pokoj_po.png` to dwa różne pokoje |
| D — Działka | 1 para z drona, w tym gotowy obrys granic |
| E — Rzut | komplet (rzut 2D, izometria 3D) |
| F, G — Wycena, KW | ekrany HTML, gotowe |
| H — Zdjęcie biznesowe | **brak** |

**Premisa Filmu 1 („nie dodaliśmy ani jednego mebla") okazała się prawdziwa
i to był najważniejszy wynik audytu.** Porównanie par klatka po klatce: sofa,
stół, szafka, telewizor, obraz, firany, kaloryfer i podłoga są identyczne —
zmienia się światło, porządek i drobne dodatki (poduszki, koc, roślina, książki).
Poduszka nie jest meblem, więc zdanie broni się dosłownie.

**Ale jest to zdanie o TYCH zdjęciach, nie o narzędziu.** `data.ts` opisuje Home
Staging jako „sprząta, ustawia meble, dodaje oświetlenie", a `navigation.ts` jako
„wirtualne dekorowanie pustego pokoju — meble, dekoracje". W innym przypadku
narzędzie meble dostawi. Spot mówi więc o konkretnym mieszkaniu („to mieszkanie
z najlepszej strony"), a nie obiecuje, że tak działa zawsze.

## Decyzje

### 1. Transformację generujemy z PARY prawdziwych zdjęć, nie z promptu

Model dostaje `start_image` = zdjęcie przed i `end_image` = zdjęcie po. Pierwsza
i ostatnia klatka są wtedy realnym materiałem AdresFlow, a model dorabia
wyłącznie przejście. To odwrotność zwykłego image-to-video, gdzie bez
`end_image` model halucynuje własny kadr końcowy.

Wybór modelu po teście na jednej parze (obie generacje obejrzane klatka po klatce):

| Model | 5 s, 16:9 | Kredyty | Wynik |
|---|---|---|---|
| `flux_3_video` 1080p | tak | **45** | odpada na cenie |
| `kling3_0` pro, sound off | tak | 8,75 | dobry, 1920×1080 |
| **`minimax_h3`** ✅ | tak | 10 | dobry, **2560×1440** |

`minimax_h3` za 1,25 kredyta więcej daje 2K, czyli zapas na najazd w kadrze
pionowym. Siedem morfów = 70 kredytów. Cała kampania: **131 kredytów**.

Prompt musi wymuszać nieruchomą kamerę i wyliczać z nazwy sprzęty, które mają
NIE drgnąć („the sofa, table, cabinet and television stay EXACTLY the same and
never move"). Bez tej listy model przesuwa meble i dowód „ten sam kadr" przepada.

### 2. Nie fabrykujemy wyników produktu

Brakujące pakiety C (pusty pokój) i H (zdjęcie biznesowe) dałoby się wygenerować
tym samym modelem w kwadrans. **Nie robimy tego.** Reklama pokazująca wynik
narzędzia musi pokazywać wynik TEGO narzędzia; podstawiona generacja to fałszywy
dowód jakości, niezależnie od tego, jak dobrze wygląda.

Kredyty idą wyłącznie na to, czego produkt nie wytwarza: przejścia między
prawdziwymi klatkami i ujęcia aktorskie (agent zamyka laptopa, agent nocą przy
monitorze, wznoszenie drona). Brakujące pary są wypisane w `README.md` jako
materiał do dosłania z produkcji.

### 3. Kadr przekłada osobny krok, nie `story.py`

`build_video()` robi `scale=increase,crop` — przycina do 9:16 po środku. Na
pionowym materiale z Higgsfielda to jest poprawne, ale na poziomym zdjęciu
wnętrza zostawia **31 % szerokości** i wycina pół pokoju, czyli niszczy dokładnie
ten dowód, o który chodzi.

Stąd `tools/frame916.py`: poziome ujęcie → pion 1080×1920 do `build/screens/`,
skąd `shot_path()` bierze je jak każde inne ujęcie. Trzy układy:

- **`hero`** — pełny kadr poziomy ostro na rozmytym tle z niego samego, najazd
  1,07×; pasmo siedzi na 0,41 wysokości, bo niżej wchodzi pod napisy;
- **`split`** — PRZED nad PO, pierwsza i ostatnia klatka morfa. Pasma mają
  **920 px, nie 1080** — para na pełnej szerokości ma 1242 px wysokości, a między
  chrome (190 px) a pierwszą linią napisu (1330 px) jest tylko 1110 px;
- **`grid`** — siatka zdjęć wpadających po jednym.

### 4. Hook messengerowy jako generator, nie jeden plik

`tools/messenger.py` generuje kompozycję HyperFrames z rozmowy zapisanej
w słowniku `CHATS`. Nowy wariant hooka to trzy linijki i **zero kredytów** —
ta sama zasada, co `VERSIONS` w `brand.py` i `STORIES` w `story.py`.

Format daje jednocześnie oba czynniki, które podnoszą zmierzony `hook_score`:
**ból** (widz czyta cudzą wiadomość o utraconej ofercie) i **ruch w klatce
zerowej** (pulsujące kropki „pisze…"). Cztery warianty: oferta, grafik,
zdjęcia, działka.

Powstają dwa pliki na wariant: pełny (z planszą-pointą, do puszczenia
samodzielnie) i `-chat` (sama rozmowa, jako ujęcie w spocie). Powód niżej.

**To jest inscenizacja i ma nią zostać.** Bez nazwiska, bez nazwy komunikatora,
bez zdania, które czyta się jak opinia konkretnego klienta — dramatyzacja
typowej sytuacji jest w reklamie w porządku, spreparowana referencja nie.

## Pułapki, które kosztowały przebieg

1. **Bramka `check` wywala plansza-pointa położona na rozmowie.** Półprzezroczysta
   warstwa nad czatem daje `text_occluded` na każdej chmurce plus zgłoszenia
   kontrastu na tekście, którego i tak nikt nie czyta. Rozwiązanie: czat gaśnie
   do zera, plansza ma pełne tło. Wygląda tak samo, przechodzi bramkę.
2. **Chrome spotu siada na nagłówku rozmowy.** Para pigułek sięga ok. 190 px,
   więc czat startuje od 200 px, nie od 0. Przy okazji hook puszczany samodzielnie
   zyskuje pasek tła marki, który czyta się jak ramka telefonu.
3. **Ostatnia wiadomość lądowała pod interfejsem Reels.** Dolne ~15 % kadru
   (od 1632 px) zasłaniają przyciski aplikacji, a to właśnie ostatnia wiadomość
   niesie ból. Dolny odstęp czatu: 190 px zamiast 34 px.
4. **Hook 7,2 s ściśnięty do 2,8 s przelatywał nieczytelnie.** `build_video()`
   dopasowuje ujęcie do przypisanych mu fraz; przy 2,8× wiadomości migają
   (README ostrzegał przy 2×). Stąd wariant `-chat` ucięty przed planszą — 5,25 s
   zamiast 7,2 s, czyli ściśnięcie 1,9×.
5. **Lektor dzieli „Adres Flow" na dwie frazy.** Nazwa jest zapisana jako dwa
   słowa (żeby nie przeczytał jej po angielsku), więc pauzuje w środku. Napisy
   idą za tym wielokropkiem — poprawianie tekstu byłoby regeneracją.

## Dwa błędy w narzędziach, naprawione przy okazji

**`detect_phrases` liczyło pustą frazę na końcu.** Gdy nagranie kończy się ciszą,
ostatnia domknięta granica ma zerową długość i skrypt meldował rozjazd
o jedną frazę, choć scenariusz był zgodny z tekstem. Ogon krótszy niż 0,05 s
jest teraz odrzucany. Sprawdzone: żaden z ośmiu wcześniejszych spotów nie zmienił
liczby fraz.

**`finalize.py` przepisywał `README.md` i `OZNACZENIA-AI.md` tylko ze spotów
zbudowanych w danym przebiegu.** `build/` jest poza gitem, więc uruchomienie po
świeżym klonie kasowało z obu dokumentów czternaście gotowych spotów — same pliki
zostawały na dysku, więc nic nie wyglądało na awarię. W rejestrze oznaczeń AI to
nie jest kosmetyka: dokument ma odpowiadać temu, co realnie publikujemy. Teraz
spot, którego nie ma z czego zbudować, ale leży w `final/`, wchodzi do dokumentów
mierzony po pliku docelowym.

## Odbiór właściciela (2026-09-03) — trzy błędy, trzy naprawy u źródła

**1. Lektor czytał „Agencie." po angielsku („Agency").** Pojedyncze polskie słowo
otwierające tekst nie daje modelowi z czego rozpoznać języka. Naprawa: polski
kontekst w tym samym zdaniu — „Agencie nieruchomości." Dotyczy spotów 16 i 17,
oba lektory przegenerowane (2 kredyty). Weryfikacja Whisperem **modelem `small`**:
`base` mylił poprawne „CRM" z „cykl" i zgłaszał błąd, którego nie było.

**2. Ujęcia szarpały, bo `build_video()` nie miał limitu przyspieszenia.**
`MAX_SLOW` pilnował tylko spowolnienia; w drugą stronę ujęcie było ściskane bez
granicy. Zmierzone w spocie 17: ekran wyceny **x15,1**, księga wieczysta **x10,4**,
biurko z wydrukami x4,7. Dodany `MAX_FAST = 1.60`; powyżej progu ujęcie jest
**cięte, nie przyspieszane** — wycinek z KOŃCA materiału, bo tam siedzi wynik.
Po zmianie żadne ujęcie w pięciu spotach nie przekracza x1,6.

**3. Chrome spotu siadał na treści ekranów produktu.** Kompozycje HTML miały
górny margines 96 px, a para pigułek brandowych sięga ok. 190 px. **To był błąd
wcześniejszy** — widać go na spocie 11 od lipca (przycisk „Pobierz transakcje"
za pigułką). Nie łapie go żadna bramka, bo obie warstwy powstają w innych
narzędziach i spotykają się dopiero w ffmpeg. Margines w `screens/assets/app.css`
podniesiony do `208px 60px 96px`; przy okazji przebudowane spoty **10–12**, które
miały tę samą wadę.

**Nie było błędem:** brak lektora w spotach 13–14. Format POV z założenia nie ma
narracji — cała treść siedzi w przyklejonej planszy, a ścieżka to sam podkład
(zmierzone −16,4 dB, czyli normalny poziom). Gdyby wersja z lektorem miała
powstać, jest to nowy spot, nie poprawka istniejącego.

## Czego świadomie nie zrobiliśmy

- **Film 3 (wirtualny remont „ruina → nowoczesne wnętrze") nie powstał.** Nie ma
  na to materiału, a i sam produkt robi co innego: `data.ts` opisuje Wirtualny
  remont jako urządzanie PUSTEGO pokoju, `navigation.ts` jako zmianę podłóg
  i ścian. Zanim powstanie spot, trzeba ustalić, która definicja jest aktualna.
- **Zdjęcia biznesowe i pusty pokój nie mają spotu** — patrz decyzja 2.
- **Hooki messengerowe nie trafiły do `final/` jako samodzielne spoty** — nie mają
  podkładu ani planszy końcowej z logo. Jeden z nich pracuje jako otwarcie
  spotu 19; pozostałe trzy czekają na decyzję, czy dokładać im oprawę.

## Do sprawdzenia przed płatną kampanią

- **„10 narzędzi"** (spot 17, lektor i napis) — liczone jako osiem pozycji
  `TOOLS` w `data.ts` plus kreator oferty plus księga wieczysta. Do potwierdzenia
  z właścicielem, bo `navigation.ts` wymienia tylko pięć i jest nieaktualny.
- **„899 zł u grafika"** (spoty 02, 08) — roszczenie porównawcze bez źródła,
  otwarte od lipca.
- **Przełącznik oznaczenia AI przy każdej publikacji** — spoty 15–19 mają
  wygenerowane ujęcia i syntetycznego lektora; rejestr w `final/OZNACZENIA-AI.md`.
