---
name: montaz-pulapki-synchronizacji
description: Cztery błędy, przez które obraz rozjeżdżał się z dźwiękiem w spotach Granitu — każdy odkryty dopiero po reklamacji właściciela
metadata:
  type: reference
---

Cztery niezależne przyczyny rozjazdu obraz/dźwięk, wszystkie wyłapane dopiero wtedy, gdy właściciel obejrzał gotowy materiał. **Żadnej nie widać w logach — każdą trzeba zmierzyć.** Pełne opisy i procedury weryfikacji: `ads/tools/README.md`.

**1. `-c copy` przy przesuwaniu ujęcia.** Kopia strumienia tnie **wyłącznie na klatkach kluczowych**, więc żądane wejście w 7,34 s lądowało nawet sekundę wcześniej. Zawsze przekodowywać przy `-ss`, nigdy `-c copy`.

**2. Ujęcie z mówiącymi ustami restartuje się po przebitce.** Każda grupa jest domyślnie przycinana od zera. Po powrocie do twarzy obraz startował od początku, a lektor leciał dalej — rozjazd rósł do siedmiu sekund. Rejestr `LIPSYNC_SHOTS` liczy punkt wejścia jako `start_bloku − start_ścieżki`.

**3. Dźwięk dłuższy niż obraz.** `loudnorm` buforuje i wypuszcza dłuższy strumień niż wejście; `amix` jeszcze to wydłuża, a `-t` na wyjściu **tego nie ucina**. Ścieżka wychodziła 20,9 s przy 14,4 s wideo. Obraz i dźwięk renderujemy **osobnymi przebiegami** i porównujemy długości przed muxem.

**4. Napisy wyprowadzane z ciszy, nie z treści.** `silencedetect` widzi tylko pauzy, więc przerwa w środku zdania robiła z niego dwa okna i cały timeline przesuwał się o jedno. Teraz każdy wpis ma pole `say` (co pada) obok `lines` (co widać), a timeline powstaje z **czasów pojedynczych słów** z Whispera.

**Rozwiązanie, które zamyka całą klasę tych błędów — pomysł właściciela:** zamiast przecinać ujęcie z twarzą, **dzielimy ekran**. Bartek leci u góry bez jednego cięcia, na dole zmieniają się przebitki. Nie ma czego rozjechać, bo nie ma czego ciąć. Buduje to `build_split_outro()`.

**Zasada na przyszłość:** dźwięk i obraz mówiącej osoby tnij **z tego samego punktu tego samego nagrania**, jednym przebiegiem. Jeśli nowy klip zaczyna się w 3. sekundzie, jego audio też musi zaczynać się w 3. sekundzie.

**Jak weryfikować, zanim pokażesz komuś plik:**
- głośność w oknach co 2 s (cisza w środku nie ruszy średniej; `-91 dB` to zawsze błąd),
- długość ścieżki audio kontra długość wideo,
- klatka z gotowego spotu w chwili `T` kontra klatka ze źródła w `T − start_ścieżki`.

Kadrowanie: przebitki w dzielonym ekranie tnij **od górnej krawędzi** — wycinek ze środka ucinał zawodnikom głowy.

**Limit tempa musi być OBUSTRONNY.** `story.py` od początku miał `MAX_SLOW`
(próg, powyżej którego spowolnienie czyta się jak slow motion), ale nie miał
odpowiednika dla przyspieszenia — ujęcie dłuższe od swojej frazy było ściskane
bez żadnej granicy. Wyszło to dopiero przy staccato: fraza „Wycena." (0,93 s)
celująca w 14-sekundowy ekran produktu dała **x15** i obraz migał. Teraz
`MAX_FAST = 1.60`, a powyżej progu ujęcie jest **cięte, nie przyspieszane** —
wycinek `want * MAX_FAST` z KOŃCA materiału, bo tam siedzi wynik (dojechana
transformacja, gotowy ekran, domknięty gest). W slocie krótszym niż dwie sekundy
widz i tak nie przeczyta procesu.

**Chrome spotu i treść ekranu produktu spotykają się dopiero w ffmpeg.**
Kompozycje HTML miały górny margines 96 px, a para pigułek brandowych sięga
ok. 190 px — pasek aplikacji i przewinięta treść siadały pod pigułkami. Żadna
bramka tego nie łapie, bo obie warstwy powstają w innych narzędziach i żadna
nie wie o drugiej. Widać to na spocie 11 od lipca. Margines w `screens/assets/app.css`
to teraz `208px 60px 96px`; po zmianie trzeba puścić `sync-css.sh`, `check`
na wszystkich ekranach i przebudować spoty, które ich używają.

**Jedna myśl wypowiedziana jako dwie frazy potrzebuje JEDNEJ planszy.**
Lektor mówi „Ceny z aktów notarialnych." i „Nie z ogłoszeń." jako dwie frazy;
dwie kolejne plansze czytają się jak dwa urwane kawałki, bo pierwsza połowa
myśli gaśnie dokładnie wtedy, gdy pada druga. Przypisanie tego samego napisu
obu frazom bez scalania daje mrugnięcie (wygaszenie na `en - 0,10` i ponowne
wejście po przerwie międzyfrazowej). Rozwiązanie w `story.py`: `caption_runs()`
scala SĄSIEDNIE frazy o identycznym napisie w jedno ciągłe okno. Ujęć to nie
dotyczy — obraz nadal zmienia się fraza po frazie.

Nie „naprawiaj" tego, dając pustą listę `lines` pierwszej frazie: plansza ląduje
wtedy na tej krótszej z dwóch i wisi 0,45 s, czyli poniżej progu czytelności.

**Przerwany render zostawia plik, który wygląda na gotowy.** `reframe.py` pisał
wprost do pliku docelowego, więc zabicie procesu w połowie zostawiało `.mp4`
z poprawną nazwą i niezerowym rozmiarem, ale bez atomu `moov` — w listingu nie do
odróżnienia od zdrowego spotu, a nie do odtworzenia. Przy 24 spotach × 4 kadry
takich plików były cztery i wyszły dopiero przy kontroli `ffprobe` po fakcie.
Teraz render idzie do `<nazwa>.part.mp4` i podmienia cel przez `os.replace()`
dopiero po sukcesie. **Rozszerzenie pliku tymczasowego musi zostać `.mp4`** —
po nim ffmpeg wybiera muxer, a `dst + ".part"` daje „Unable to choose an output
format". Po każdym masowym przekładaniu kadrów przepuść komplet przez `ffprobe`;
`finalize.py` sprawdza dekoder tylko na masterach.
