# „System z klocków" — wersja wow (pomysł, Higgsfield)

**Data:** 2026-12-10 · **Status:** v3 (13.12.2026): firma jako makieta 3D (chaos → porządek), ludzie, dane z HTML, moduły Open Mercato podpisane; 46 s z dźwiękiem; finał 1080p czeka na akceptację.
**Skąd:** Mateusz po obejrzeniu wieży z HTML (`screens/block-tower`): „bardzo proste animacje,
chcę coś dużo mocniejszego, bardziej konkretnego". Wieża z HTML zostaje jako tania wersja
i wizualizacja na stronę. Ta karta opisuje rolkę reklamową, która ma zatrzymać kciuk.

## Pomysł w jednym zdaniu

Kamera jest **w środku** świata klocków. Drogie narzędzia spadają na krzywy stos i **wybuchają
w zwolnionym tempie prosto w obiektyw**. Z ciemności wynurza się rozżarzony pomarańczowy
fundament, a moduły zatrzaskują się na nim z metalicznym klikiem, podczas gdy kamera okrąża
rosnącą wieżę. Na koniec światło z wieży rozlewa się na miniaturową halę produkcyjną, bo to
jest firma widza. Między ujęciami 2× Mateusz na kamerze: prawdziwy, bez AI.

Różnica względem HTML: fizyka, odłamki, głębia ostrości, ruch kamery i światło. Tego płaską
animacją nie zrobimy (Three.js dałby 3D, ale nie fotorealizm i nie w rozsądnym czasie).

## Ujęcia (9:16, ~24 s)

| # | Sek. | Co widać | Źródło | Klatki startu/końca |
|---|---|---|---|---|
| 1 | 0–3 | **Hook.** Makro: ciężki, błyszczący klocek-narzędzie spada w slow-mo na krzywy stos, kamera nurkuje za nim. Stos przechyla się. | Higgsfield, 5 s → cięcie do 3 s | start: `b1-premium-stack` |
| 2 | 3–6 | Stos pęka. Wybuch w zwolnionym tempie, odłamki lecą w kamerę, czerwony błysk. | Higgsfield, 5 s | start: `b1`, koniec: `b2-explosion` |
| 3 | 6–8,5 | **Mateusz:** „Kiedyś każdy nowy klocek był problemem. Nie gadał z poprzednim." | nagranie | — |
| 4 | 8,5–12 | Ciemność. Z podłogi wynurza się rozżarzony pomarańczowy fundament, fala światła biegnie po posadzce. | Higgsfield, 5 s | koniec: `a2-foundation` (przegenerowany z prostokątnymi zaczepami) |
| 5 | 12–17 | Moduły spadają z góry i **zatrzaskują się** jeden po drugim; kamera okrąża wieżę o ~120°. | Higgsfield, 5 s | start: `a2`, koniec: `a3-tower-on-foundation` |
| 6 | 17–20 | Impuls światła z fundamentu na szczyt, kamera odjeżdża w górę: wieża stoi w środku miniaturowej hali produkcyjnej, która się rozświetla. | Higgsfield, 5 s | start: `a3`, koniec: nowa grafika GPT „hala" |
| 7 | 20–24 | **Mateusz:** „2027: składasz z klocków, ale na jednym fundamencie." + stoper 40 → 5–10 min (HTML, `final/`) + plansza końcowa | nagranie + HTML | — |

Polski tekst na ekranie i stoper kładziemy w HTML (HyperFrames), nie w generatorze. Klatki
startu i końca robimy w GPT Image (Codex, bez kredytów Higgsfield). Dzięki temu Higgsfield
dostaje gotowy kadr i tylko go ożywia, a my nie płacimy za losowanie kompozycji.
Dźwięk: kliki zatrzasków i huk wybuchu z biblioteki efektów, nie z generatora.

## Model i koszt (wycena z Higgsfield 10.12.2026, bez generowania)

| Wariant | Koszt za ujęcie 5 s |
|---|---|
| Seedance 2.5, szkic 480p (do iteracji) | **15 kr.** |
| Seedance 2.5, 1080p, klatka startu + końca | **80 kr.** |
| Cinema Studio 3.0, 1080p (alternatywa „kinowa") | **65 kr.** |

**Budżet na 5 ujęć AI:** ~3 szkice na ujęcie (5 × 3 × 15 = 225) + finał 1080p (5 × 80 = 400)
+ zapas na 2 poprawki (160) ≈ **~800 kredytów**. To szacunek: zależy od tego, ile szkiców
trzeba, zanim fizyka „siądzie". Szkic Seedance da się potem dokończyć w 1080p bez losowania od nowa.

**Stan konta Higgsfield dziś: 0 kredytów, plan free.** Żeby ruszyć, trzeba dokupić kredyty.
To Twoja decyzja, ja niczego nie kupuję ani nie generuję.

## Czego to wymaga od Ciebie

1. Zgoda na kredyty (~800) i doładowanie konta.
2. Dwa krótkie nagrania na kamerze (ujęcia 3 i 7, tekst w tabeli). Resztę składam sam.
3. Wybór: Seedance (tańsza iteracja przez szkice) czy Cinema Studio (mocniejszy „film look",
   bez trybu szkicu). Rekomenduję Seedance: szkice po 15 kr. pozwalają trafić ruch, zanim zapłacimy za 1080p.

## Oznaczenie AI — wraca

Ujęcia 1, 2, 4, 5 i 6 to treść generowana AI (art. 50 ust. 4 AI Act). Rolka dostaje znak
„Wideo zawiera sceny wygenerowane z pomocą AI" w kadrze przez pierwsze ~4 s (y ≥ 250) oraz
ręczny przełącznik AI przy publikacji. Nagrania Mateusza, tekst i stoper z HTML to nie AI.

## Twarde zasady — jak w pozostałych wariantach

- Jedyna liczba: 40 min → 5–10 min (przygotowanie jednej oferty, szwalnia).
- Zero nazw i logotypów narzędzi w obrazie (klocki-narzędzia to „drogie materiały", jak w `b1`).
- Zero prawdziwych klientów; hala w ujęciu 6 jest ogólna, bez szyldów.
- Prompty: bez tekstu, liter i cyfr w kadrze; klocki z prostokątnymi zaczepami (nie LEGO).

## Kolejność, gdy dasz zielone światło

1. Przegenerować `a2` (prostokątne zaczepy) i dorobić grafikę „hala" w GPT (0 kr., ~10 min).
2. Szkice 480p wszystkich 5 ujęć, pokazuję zestaw (link w tailnecie).
3. Poprawki promptów tylko tam, gdzie ruch nie siadł.
4. Finał 1080p, montaż z nagraniem Mateusza, napisy i oznaczenie AI w HTML.

## Szkice 13.12.2026 (Seedance 2.5, 480p, z dźwiękiem z generatora)

Podgląd całości (21 s, 4 ujęcia, znak AI przez 4 s): `blocks-hf-draft.mp4` w tailnecie
(`pliki/flowbiz-klocki-2027/`), pojedyncze ujęcia `hf-shot1..4-draft.mp4`. Pliki poza gitem
(`build/hf-blocks/`). Kadry startowe: grafiki GPT z dopełnioną górą do 9:16 (`a2` pominięte — wypustki LEGO).

| # | Ujęcie | Job ID (do dokończenia w 1080p przez `draft_job_id`) |
|---|---|---|
| 1 | stos premium, spada chromowa kostka, stos się przechyla | `f8c27a47-564d-45d3-b4c2-2f6561686746` |
| 2 | wybuch w slow-mo w obiektyw, ciemność | `98d1f16e-f052-4aba-9cbd-9c56349293a6` |
| 3 | fundament z falą światła, moduły zatrzaskują się w wieżę | `e360ec73-c344-45ad-8d59-1a34938d9c5b` |
| 4 | impuls po szwie, nowy moduł, odjazd do hali produkcyjnej | `af2d75af-15f0-4ebe-858e-4f717bf9ac1a` |

Koszt: 63 kr. (saldo 1096,75 → 1033,75). Dokończenie 4 ujęć w 1080p z tych samych szkiców
(bez losowania od nowa) — szacunek ~4 × 80 kr.

## v2 — klocki + aplikacja, dane, excele (13.12.2026, 0 kr.)

Uwaga Mateusza po szkicach: „fajnie to wygląda, ale musimy pokazać aplikację, dane, excele —
chaos w infrastrukturze, chaos w firmie". Same klocki są metaforą, której właściciel firmy nie
rozpozna jako swojej. Dlatego między ujęcia AI weszły ekrany z HTML (dane fikcyjne, bez AI):

| # | Sek. | Co | Źródło |
|---|---|---|---|
| 1 | 0–3 | stos premium, spada kostka | Higgsfield `shot1` |
| 2 | 3–10 | **chaos w infrastrukturze** (narzędzia każdy z każdym, kable czerwienieją, błędy synchronizacji) → **chaos w firmie** (kopie `klienci_FINAL_v3.xlsx`, duplikaty klientów, `#ADR!`, rabat Nordtex 8% / 12% / 10% z trzech źródeł, telefon) → przeciążenie, błysk | nowy klocek `screens/company-chaos` |
| 3 | 10–14,4 | wybuch w obiektyw | Higgsfield `shot2` |
| 4 | 14,4–20,4 | fundament, moduły w wieżę | Higgsfield `shot3` |
| 5 | 20,4–25,3 | aplikacja: Klienci → Oferty → Magazyn | klocek `system-moduly-przelot` 0,3–5,2 s |
| 6 | 25,3–31,3 | excele wsiąkają w konfigurator, 40 → 5–10 min, oferta gotowa | klocek `oferta-chaos-do-systemu` 2,2–8,2 s |
| 7 | 31,3–36,3 | impuls po wieży, hala | Higgsfield `shot4` |

Dźwięk części HTML: syntetyczne efekty z `screens/company-chaos/sound_design.py` (deterministyczne,
bez bibliotek i bez AI), zsynchronizowane z osiami czasu scen. Podgląd: `blocks-hf-v2.mp4`
w tailnecie. Nagrania Mateusza (ujęcia 3 i 7 z tabeli wyżej) jeszcze nie wpięte.

## v3 — firma 3D, ludzie, moduły OM podpisane (13.12.2026, 60 kr.)

Uwagi Mateusza po v2: moduły-klocki mają pokazywać, że to moduły Open Mercato; chaos także
inaczej — ludzie i cała firma fizycznie w 3D; kolorystyka flowbiz. Kadry startowe z GPT
(`gpt/generate-company.sh`, figurki makiety bez twarzy, paleta #0B0B0D / #FF6A1A / #1D1D22,
czerwień #B8443C tylko dla problemów), szkice Seedance 2.5 480p z dźwiękiem:

| # | Sek. | Co | Źródło | Job ID |
|---|---|---|---|---|
| 1 | 0–5 | „Chaos w firmie." — przelot nad makietą firmy (biuro, magazyn, szwalnia, rampa) | HF `d1-company` + `caption-cards` | `12b2b2ca-2705-4208-8e56-f71442b081a2` |
| 2 | 5–10 | „Chaos u ludzi." — biurko, segregatory, telefon, kłótnia o wydruki | HF `d2-people` + `caption-cards` | `b089af7b-b299-464a-8da6-dede5ea85dff` |
| 3 | 10–17 | „Chaos w infrastrukturze." → „Chaos w danych." | HTML `company-chaos` | — |
| 4 | 17–21,4 | wybuch | HF `shot2` | `98d1f16e-…` (wyżej) |
| 5 | 21,4–28,9 | moduły z ikonami zatrzaskują się; zamrożenie + podpisy Klienci / Oferty / Magazyn / Portal klienta / Asystent AI na fundamencie „Open Mercato" | HF `e1-modules` + `module-labels` | `92cf6aec-dbb7-49c4-accb-e80b77e0a65f` |
| 6 | 28,9–33,8 | aplikacja: moduły | HTML `system-moduly-przelot` | — |
| 7 | 33,8–39,8 | excele → konfigurator, 40 → 5–10 min | HTML `oferta-chaos-do-systemu` | — |
| 8 | 39,8–46,3 | „Cała firma na jednym fundamencie." — przemiana chaosu w porządek | HF `d3-transform` (start d1, koniec d3) + `caption-cards` | `92d94a7d-d068-468c-926f-8e4395424f89` |

Znak AI w v3 na dole kadru (y 1700), bo górę zajmują nagłówki. Podgląd: `blocks-hf-v3.mp4`.
Za długa na rolkę (46 s) — do skrócenia po wyborze ujęć.
