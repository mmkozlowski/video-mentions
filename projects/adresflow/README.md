# AdresFlow — reklamy wideo 9:16

Spoty pod Reels / TikTok / Shorts dla [AdresFlow](https://adresflow.com) — Studio AI
dla agentów nieruchomości. Kod aplikacji: `~/Repo/adresflow-v2`.

**Gotowe spoty: [`final/`](final/) — 19 sztuk z opisem, gdzie którego użyć.**

## Katalogi

| | Co tam jest | W gicie |
|---|---|---|
| `final/` | 19 gotowych spotów 1080×1920 + `README.md` z indeksem | tak |
| `final/1x1/`, `final/4x5/`, `final/16x9/` | te same spoty w kwadracie, feedzie Meta i poziomie | **nie** — `reframe.py` |
| `assets/shots/` | ujęcia z Higgsfielda (`raw-*.mp4`) — kupione za kredyty | tak |
| `assets/voice/` | lektorzy (`vo-*.mp3`) + testy głosów | tak |
| `assets/music/` | `music.mp3` (wybrany podkład) + `library/` (YouTube Audio Library) | tak |
| `assets/photos/` | zdjęcia produktowe: home staging przed/po, działki, rzuty | tak |
| `assets/reference/` | inspiracje i materiały poglądowe | tak |
| `final/static/` | statyczne kreacje: 9:16 (Stories/Reels), 4:5 i 1:1 + rejestr AI | tak |
| `screens/` | ekrany produktu jako kompozycje HTML → wideo; `messenger/` to hook rozmowy, generowany przez `tools/messenger.py` | tak |
| `tools/` | pipeline montażu (Python + ffmpeg + Pillow) | tak |
| `build/` | wszystko odtwarzalne: złożone spoty, warstwy, cache, ekrany | **nie** |

## Kadry

Każdy spot wychodzi w czterech kadrach: master `final/` (9:16) plus wyprowadzone
`final/1x1/`, `final/4x5/` i `final/16x9/`.

**4:5 (1080×1350) to najwyższy kadr dopuszczalny w feedzie Meta** — zajmuje
więcej ekranu niż kwadrat i, w odróżnieniu od 9:16, nie jest tam przycinany.

**Cały materiał źródłowy jest pionowy** (720×1280 albo 1440×2560) — nie mamy ani
jednego ujęcia poziomego. To determinuje sposób przekładania:

| Kadr | Materiał fotograficzny | Ekrany produktu i POV |
|---|---|---|
| 9:16 | natywny | natywny |
| 1:1 | przycięty (bohater zostaje) | rozmyte tło |
| 16:9 | rozmyte tło | rozmyte tło |

Przycięcie pionu do 16:9 zostawia **31 % wysokości** i ucina głowy, dlatego
poziom powstaje metodą „rozmyte tło z tego samego ujęcia + ostry pion na
środku". To standard przy przekładaniu pionu na poziom, ale **nie zastąpi
materiału nakręconego natywnie w poziomie** — jeśli 16:9 ma być głównym
kanałem, warto wygenerować ujęcia od nowa.

Ekrany produktu i spoty POV nigdy nie są przycinane: w POV plansza-hook siedzi
u góry, a wymagany prawnie znak AI u dołu — każde przycięcie wywala jedno albo
drugie.

Napisy siedzą niżej w 9:16 (0,693 wysokości) niż w niższych kadrach (0,56) —
przy tym samym ułamku druga linia lądowała dokładnie na znaku AI.

```bash
python3 tools/story.py 1x1 16x9       # wybrane kadry
python3 tools/story.py wycena 1x1     # jeden spot, jeden kadr
```

## Kadry

Master jest **pionowy**. Kwadrat i poziom wyprowadza `tools/reframe.py`:
ostry pion na środku, rozmyte tło zrobione z tego samego ujęcia.

Dlaczego nie przycinamy: cały materiał źródłowy jest pionowy (720×1280 albo
1440×2560), a kadr 16:9 wycięty z 9:16 zostawia **31 % wysokości** i ucina
głowy. Nie mamy ani jednego ujęcia poziomego.

Świadomy kompromis: napisy, plansze i znak AI są wypalone w pionie, więc
w kwadracie i poziomie wychodzą mniejsze. Wersja bez tego kompromisu wymagałaby
przebudowy każdego spotu natywnie pod kadr, czyli utrzymywania trzech układów
graficznych zamiast jednego — nie warto, dopóki 9:16 jest głównym kanałem.

## Jak to działa

```
assets/shots/     ┐
assets/voice/     ├─→  tools/story.py  ─→  build/  ─→  tools/finalize.py  ─→  final/
assets/music/     │
build/screens/    ┘         ↑
    ↑                  build/overlays/
screens/render.sh      tools/brand.py
```

**Lektor prowadzi montaż, nie odwrotnie.** `story.py` tnie jeden plik głosu na
frazy przez `silencedetect`, a długość ujęć i timing napisów wynikają z długości
fraz. Dlatego lektora generuje się **jednym wywołaniem na cały spot** — osobne
wywołania dają dryf barwy i słychać dwie różne osoby.

Szczegóły: [`tools/README.md`](tools/README.md) · ekrany produktu:
[`screens/README.md`](screens/README.md)

## Odtworzenie od zera

```bash
python3 tools/check.py                 # BRAMKA — puść ją przed każdą wysyłką
./screens/render.sh                    # ekrany HTML → build/screens/  (0 kredytów)
python3 tools/messenger.py --all       # hooki messengerowe → build/screens/ (0 kredytów)
python3 tools/frame916.py              # ujęcia poziome → piony → build/screens/
python3 tools/brand.py                 # plansze i napisy → build/overlays/
python3 tools/story.py                 # spoty narracyjne → build/
python3 tools/render.py                # krótkie warianty → build/
python3 tools/pov.py                   # spoty POV: grade + muzyka → build/
python3 tools/finalize.py              # weryfikacja + kopia do final/
python3 tools/reframe.py               # kadry 1:1, 4:5 i 16:9 z gotowych pionów
python3 tools/posters.py               # statyczne kreacje → final/static/ (0 kredytów)
```

**`python3` musi mieć Pillow.** Na tej maszynie ma go tylko
`/opt/homebrew/bin/python3.13` — `python3` z PATH-a wywala się na
`ModuleNotFoundError: No module named 'PIL'`. HyperFrames z kolei wymaga
Node ≥ 22 (`nvm use 22`), a domyślny jest 20.

Kolejność ma znaczenie: `story.py` bierze ujęcia z `build/screens/`, więc
`messenger.py` i `frame916.py` muszą pójść przed nim.

Nowy spot zwykle **nie wymaga nowych generacji** — sprawdź najpierw
`assets/shots/` i `assets/photos/`.

## Dźwięk: dwie pułapki, które nie dają się zauważyć

**Nie renderuj obrazu i dźwięku jednym wywołaniem ffmpeg.** Przy 26 wejściach
(bazowe wideo, chrome, znak AI, ~21 warstw napisów, lektor, podkład) ffmpeg
oddawał ścieżkę **21,3 s zamiast 27,44 s** — lektor kończył się sześć sekund
przed obrazem. `compose()` robi to teraz w trzech krokach: obraz bez audio →
dźwięk osobno → `-c copy` mux.

**Po każdym `loudnorm` dawaj `aresample`.** Filtr podnosi sample rate (u nas
44,1 → 96 kHz), a AAC 96 kHz część dekoderów odtwarza w złym tempie. Dotyczyło
to wszystkich 27 spotów.

**Metadane kłamią.** `ffprobe` czyta długość z kontenera i pokazywał poprawne
27,44 s przy ścieżce, która dekodowała się do 21,3 s. `compose()` mierzy teraz
zdekodowaną długość i przerywa build przy różnicy ponad 0,5 s.

## Zasady, które kosztowały kredyty

- Kredyty idą **wyłącznie** na generacje (ujęcia, głos). Typografia, plansze,
  napisy, montaż i muzyka są lokalne — zmiana copy nie kosztuje ani kredyta.
- Ekranów produktu **nie generuj modelem wideo** — UI wychodzi papką, a polskie
  napisy bełkotem. Są pisane jako HTML w `screens/`.
- Otwieraj spot **bólem odbiorcy i ruchem**, nie opisem funkcji (zmierzone).
- O własnej cenie nie mówimy — prowadzimy do 30 darmowych kredytów.
- Spoty POV (13–14) **łamią bramkę `check` celowo** — weryfikuj je `snapshot`-em.
- **Każdy spot musi mieć wpis w `AI_MAP`** (`tools/finalize.py`) i włączony
  przełącznik AI przy publikacji — patrz [`final/OZNACZENIA-AI.md`](final/OZNACZENIA-AI.md).

Pełna lista: [`../../.ai/MEMORY.md`](../../.ai/MEMORY.md) ·
realia branży: [`ai/realia-agenta-nieruchomosci.md`](ai/realia-agenta-nieruchomosci.md)

## Pułapki układu katalogów

- **`build/` jest poza gitem, więc plik źródłowy, który tam trafi, znika z repo.**
  Przy wydzielaniu repo `rzut3d-8s-raw.mp4` (źródło wariantu `v1`) został
  zaklasyfikowany jako eksperyment i wylądował w `build/` — `render.py` przestał
  budować spot 08, a błąd wyszedł dopiero przy następnym pełnym przebiegu.
  Po zmianach w układzie warto przepuścić kontrolę: każdy plik z `SHOTS`,
  `JOBS`, `music.mp3` i `vo-*.mp3` musi istnieć w `assets/`.
- **`screens/sync-css.sh` rozsyła arkusze do projektów kompozycji** — projekty
  nie współdzielą `assets/`, bo ścieżka `../assets/` 404-uje w Studio. Uruchom go
  po każdej zmianie w `screens/assets/*.css`.

## Bramka jakości — `tools/check.py`

**Puszczaj ją przed każdą wysyłką.** Sprawdza to, czego nie widać na
stopklatce, a co i tak wychodzi przy odbiorze:

| Co liczy | Co złapało |
|---|---|
| napis kontra lektor (Whisper + rdzenie słów) | synteza czytająca „agencie" jako „Agency" |
| tempo każdego ujęcia | ekran wyceny lecący ×15 |
| geometria napisu | kwadratowe pasmo rzutu 3D wchodzące pod napis na 7 spotach |
| napis nad ujęciem, które samo jest tekstem | plansza na czacie |
| pas interfejsu Reels (dolne 15 %) | napis pod przyciskami aplikacji |
| plik, rozdzielczość, klatkaż, audio, wpis w `AI_MAP` | uszkodzony render, brak wpisu w rejestrze AI |

Czego **nie** robi: porównanie napisu z lektorem jest heurystyką na rdzeniach
słów, więc łapie gruby rozjazd, a nie literówkę czy złą odmianę. „✓" znaczy
„nic nie odpadło od sensu", nie „copy jest poprawne".

```bash
python3 tools/check.py            # całość (z Whisperem, wolne)
python3 tools/check.py --quick    # bez Whispera, sekundy
python3 tools/check.py meble      # jeden spot
```

## Materiał do dosłania z produkcji

Spoty 15–19 pokazują **prawdziwe pary zdjęć AdresFlow** — pierwsza i ostatnia
klatka każdej transformacji to realny wynik narzędzia, model dorabia tylko
przejście. Dlatego brakujących par **nie generujemy sami**: podstawiona
generacja byłaby fałszywym dowodem jakości narzędzia. Czego brakuje:

| Czego brakuje | Do czego |
|---|---|
| 10 par przed/po z **jednej** nieruchomości | siatka „wgrywasz zdjęcia → dostajesz gotowe" mówi dziś „zdjęcia", a nie „całe mieszkanie", bo cztery pary, które mamy, są z co najmniej dwóch lokali |
| para dla **Pustego pokoju** (umeblowany → pusty) | `puste.jpeg` i `pusty_pokoj_po.png` to dwa różne pokoje, nie para |
| para dla **Zdjęcia biznesowego** (zwykłe → portret) | narzędzie nie ma ani jednego spotu |
| **Wirtualny remont** — co narzędzie robi naprawdę | `data.ts` mówi „urządza pusty pokój", `navigation.ts` „zmienia podłogę i ściany"; spot nie powstanie, póki to nie jest ustalone |

## Otwarte

- ~~**Spot 01 został na 30 kredytach.**~~ **NIEAKTUALNE (2026-09-03).**
  Transkrypcja `vo-ugc.mp3` (20,45 s, Whisper `small`, pełne pokrycie) pokazuje,
  że agentka **w ogóle nie mówi o kredytach** — dub kończy się na „Pusta działka,
  już widzisz dom." Plansza końcowa mówi 15 i nic jej nie przeczy. Wpis pochodził
  najpewniej z wcześniejszej wersji dubbingu, wymienionej później; blokował spot
  bez powodu.

- **Spot 01 mówi „ponad tysiąc złotych", spoty 02 i 08 mówią „899 zł"** — dwie
  różne kwoty za to samo u konkurencji, w jednej bibliotece. Do ujednolicenia
  przed płatną kampanią, razem ze źródłem (niżej).

- **Brak eksportu PDF w produkcie** — spot 12 mówi „gotowe ogłoszenie do wysłania",
  bo krok 4 kreatora daje tylko *Kopiuj / .txt / podgląd / stronę HTML*.
- **„899 zł u grafika"** (spoty 02, 08) wymaga źródła przed płatną kampanią.

- **„10 narzędzi"** (spot 17, w lektorze i w napisie) — policzone jako osiem
  pozycji `TOOLS` w `data.ts` plus kreator oferty plus księga wieczysta.
  Do potwierdzenia z właścicielem: `navigation.ts` wymienia tylko pięć i jest
  nieaktualny, a liczba w reklamie musi się bronić.
- **Spoty 01–09 zbudowane przed fixem klatkażu** w `story.py` — mają ok. 0,6 s
  naddatku obrazu nad lektorem. Warte przebudowy przy najbliższej zmianie.

## Połączenia z repo

- `~/Repo/adresflow-v2` — kod produktu; stąd liczby w copy (np. kredyty na start: `internal-metrics.repository.ts`), ekrany do odtworzenia w HTML
- Marka AdresFlow jest w repo produktu, nie w FlowBiz
- Biblioteka muzyki `assets/music/library/` (YouTube Audio Library) — używa jej też `recording-library`
