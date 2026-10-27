# Jak montujemy video — film, ekrany, efekty, teksty

Film dla zamkniętej społeczności (Discord): jak składamy wideo, skąd bierzemy pomysły
i jak powstają plansze. Pokazuje przy okazji **wszystkie 12 wzorców ruchu** z katalogu
`projects/youtube/Animation flowbiz youtube/SPEC.html` — każda plansza inny efekt,
podpisany w lewym dolnym rogu. Bez planszy reklamowej; małe logo flowbiz w rogu.

Źródło: [`../../screens/how-we-edit-video/scene.html`](../../screens/how-we-edit-video/scene.html)
(HyperFrames 0.8.145, styl wstawek YouTube: bursztyn `#F5A623` na `#0A0A08`, DM Sans 900).
Decyzja: [`../../ai/decisions/2026-10-27-film-jak-montujemy-katalog-efektow.md`](../../ai/decisions/2026-10-27-film-jak-montujemy-katalog-efektow.md).

## Pliki

| Plik | Co to | W gicie? |
|---|---|---|
| `how-we-edit-video-16x9.mp4` | cały film, 1920×1080, 30 fps, 64 s, 6,3 MB, bez dźwięku | nie (`*.mp4` poza gitem) |
| `effects/NN-<efekt>.mp4` | ten sam film pocięty na 11 plansz — klocki do rolek | nie |
| `screens/NN-<plansza>.png` | ustawiona klatka każdej planszy | tak |
| `flow-montazu.png` | statyczna grafika flow (do posta) | tak |

Odtworzenie MP4 po klonie:

```bash
cd projects/flowbiz
./screens/render.sh how-we-edit-video          # → build/how-we-edit-video-16x9.mp4
# grafika flow: screens/how-we-edit-video/flow-graphic.html → zrzut 1920×1080 Chrome headless
```

Kopia na tailnecie: `https://macbook-pro-mateusz.taild4f545.ts.net/pliki/jak-montujemy-video.mp4`
i `…/pliki/jak-montujemy-video-efekty/` (klipy + ekrany).

## Plansze i efekty

| # | Czas | Plansza | Efekt (nr ze SPEC) | Kiedy go używać (SPEC) |
|---|---|---|---|---|
| 01 | 0,0–4,4 | Jak montujemy video | wjazd spod maski + belka | domyślne wejście tekstu (zatwierdzone 21.08) |
| 02 | 4,4–12,2 | Spot AI | 01 ścieżka panoramiczna + 03 odjazd kamery | proces z kolejnością; potem całość naraz |
| 03 | 12,2–17,6 | Short z telefonu | 07 maszyna do pisania + 08 skreślenie | coś pisze człowiek/agent; „to nie X, to Y” |
| 04 | 17,6–22,6 | Długi YouTube | 06 licznik | liczba jest treścią; kolor zamiast podskoku |
| 05 | 22,6–27,8 | Inspiracje | 04 rozjazd zlepka | „nie miesza się ich ze sobą”; stos widoczny od 1. klatki |
| 06 | 27,8–35,0 | Od specu do montażu | 02 narodziny na środku | element trzeba przeczytać, zanim stanie się jednym z wielu |
| 07 | 35,0–40,2 | PNG kłamie | 05 wycieraczka | porównanie, w którym druga strona ma zaskoczyć |
| 08 | 40,2–46,4 | Pętla poprawek | 10 układ radialny | cykl, nie ciąg kroków |
| 09 | 46,4–50,6 | Stack | 12 sprężyna | wejście elementów listy |
| 10 | 50,6–57,4 | Zasady | 09 typografia kinetyczna | widz czyta dokładnie to, co słyszy |
| 11 | 57,4–64,0 | Od spotu do odcinka | 11 rozlewanie | treścią jest zmiana rozmiaru |

Treść plansz jest z repo (pamięć `.ai/memory/`, ADR-y, commity), z jednym wyjątkiem:
zdanie na planszy 03 („nagrałem to telefonem [pauza 1,8 s]…”) jest **przykładowe**, nie cytatem.

## Teksty na Discord

### 1. Jak montujemy (do grafiki `flow-montazu.png`)

> **Jak montujemy video** (flow na grafice 👇)
>
> Ciężką robotę robią skrypty (Python + ffmpeg) z Claude Code. Wszystko trzymamy w jednym repo.
>
> **Stack:** ffmpeg, Pillow/ImageMagick, HyperFrames (HTML → wideo), Whisper (mlx), Higgsfield (wideo: Kling, Seedance, Veo; obrazy: GPT Image), Veo 3.1 przez Gemini API, ElevenLabs
>
> **1. Spot AI (9:16):** scenariusz → lektor jednym plikiem → ujęcia z generatora i plansze z HyperFrames → montaż skryptem pod frazy lektora (napisy, muzyka, ducking) → 16:9 i 1:1 wyprowadzone z pionu
>
> **2. Short z telefonu (9:16):** nagranie → Whisper ze znacznikami co słowo → lista cięć i zgrubny skład do akceptacji → napisy i przebitki (tylko obraz, dźwięk zostaje bez zmian) → muzyka na końcu
>
> **3. Długi YouTube (~16 min gadanej głowy):** arkusz montażowy (która wstawka na które zdanie) → Whisper i rozmyte dopasowanie fraz dają dokładną sekundę każdej wstawki → wstawki z HyperFrames jako .mov z alfą → skrypt składa zgrubną wersję z planu → szlif i eksport
>
> **Zasady:**
> • Kredyty AI idą tylko na generowanie, montaż liczymy lokalnie
> • Lektor jako jeden plik, inaczej głos dryfuje
> • Skład sprawdzamy transkrypcją, nie na słuch
> • Polska mowa w klipie AI to bełkot, więc nagrywamy po angielsku i dubbingujemy

### 2. Jak przygotowujemy plansze i skąd bierzemy inspiracje

> **1. Inspiracje**
> • **Biblioteka reklam Meta**: aktywne reklamy z Polski, posortowane po zasięgu. Claude Code przegląda je Playwrightem, bez logowania. Notujemy hooki i formaty, co bierzemy, a czego nie.
> • **Ściągnięte filmiki** z Facebooka jako referencja formatu. Jeden format „POV” skopiowaliśmy 1:1 do skryptu `pov.py`.
> • **Miniatury**: 64 miniatury z 4 kanałów, bierzemy tylko konstrukcję, nie wygląd.
> • **Playbooki reklamowe** z GitHuba (open source, MIT) jako materiał dla Claude Code.
>
> **2. System plansz**
> • Start od paczki z 16 scenami GSAP i jednej karty `SPEC.html` z całym systemem: paleta (bursztyn na prawie czerni), DM Sans, skala pisma, 12 wzorców ruchu i katalog scen
> • Każda plansza to HTML + GSAP. Render klatka po klatce (Playwright/HyperFrames + ffmpeg) do `.mov` z kanałem alfa
>
> **3. Testy, zanim cokolwiek wejdzie do montażu**
> • Arkusz testowy: 10 wariantów jednej linii tekstu przepuszczonych przez kompresję h.264. Na PNG wszystko wygląda dobrze, a na wideo mały bursztynowy tekst się rozsypuje (kolor ma 4× mniejszą rozdzielczość niż jasność).
> • Każdą wstawkę sprawdzamy na **prawdziwej klatce z nagrania**, nie na ciemnym podglądzie
> • Z tego wyszły standardy: tekst wysuwa się spod maski, blok stoi po lewej, żeby nie zasłaniać twarzy, a mały bursztynowy tekst zawsze leży na ciemnej pigułce
>
> **4. Pętla odbioru**
> • Kolejne wersje (v1…v6) idą do akceptacji i każdą uwagę zapisujemy jako regułę, żeby nie wracała
>
> **5. Skille i MCP w Claude Code**
> • **Higgsfield MCP**: generowanie, plus `virality_predictor` do oceny hooka (uwaga: ocenia obraz, a nie tekst, bo dwa warianty różniące się tylko hasłem dostały ten sam wynik)
> • **Skill `meta-ads`** + MCP Meta Ads: szkice kampanii

Pominięte celowo: nazwy firm i kanałów, z których braliśmy inspiracje, oraz panel
Ads Studio (promocja flowbiz — post idzie do zamkniętej społeczności). Niepotwierdzone
w repo, więc nie wpisane: narzędzie do pobierania z Facebooka (znamy tylko nazwę pliku
z `FDownloader.Net`), yt-dlp, TikTok.

## Pilot rolki IG: „PNG kłamie”

Decyzje (27.10): **jedna rolka pilotowa**, **dzielony ekran** (twarz u góry, plansza
u dołu, głos leci dalej), **konspekt + dokładny hook**, reszta mówiona po swojemu.
Twarz tylko z prawdziwego nagrania — lip-sync AI po polsku nie działa
(`.ai/memory/lipsync-ai-nie-dziala-pl.md`). Montaż: pipeline `projects/shorts IG/`.

**Nagranie:** telefon w pionie, **twarz w górnej połowie kadru** (dolna idzie pod planszę),
30–45 s, dwa podejścia. Potknięcia zostają — liczy się autentyczność
(`.ai/memory/autentycznosc-bije-gladkosc.md`).

**Hook (dokładnie, pierwsze 2–3 s):**
„Na podglądzie ten napis był idealny. Na Instagramie wyglądał jak pogryziony.”

**Konspekt:**
1. Pokaż problem — *plansza: wycieraczka PNG → h.264, wchodzi na słowie „pogryziony”*.
2. Dlaczego: wideo trzyma jasność w pełnej rozdzielczości, a kolor w ćwiartkowej.
   Biały napis ma krawędź w jasności i przeżywa. Bursztynowy ma ją w kolorze — rozsypuje się.
3. Co robimy: mały kolorowy tekst zawsze na ciemnej pigułce albo biały.
4. Jak sprawdzamy: każdą wstawkę na prawdziwej klatce z nagrania, nie na ciemnym podglądzie.
5. Domknięcie **pytaniem**, nie deklaracją: „Sprawdzasz swoje napisy po kompresji, czy tylko na podglądzie?”

**Do przygotowania po nagraniu:** plansza 07 w układzie dolnej połowy pionu
(1080×960), kotwice na słowach z Whispera, napisy w pasie pod planszą.
