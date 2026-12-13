---
typ: koncepcja (etap pomysłów, do decyzji MK)
data: 2026-12-12
autor: sesja animacji technicznych (cmo)
status: do decyzji MK
probka: https://macbook-pro-mateusz.taild4f545.ts.net/pliki/ai-exe/ai-exe-probka-01.mp4
klatki: https://macbook-pro-mateusz.taild4f545.ts.net/pliki/ai-exe/probka-01-klatki.jpg
koszt: 1 kr Higgsfield (próba na jednym obrazku), reszta kodem (0 kr)
---

# AI.EXE + shorty asystent-ai.pl: kierunki i próbka (12.12.2026)

Źródła: vault-ops `marketing/plans/2026-12-12-plan-higgsfield.md` (brief 4, tor 7),
`marketing/content/youtube/_abc-ai/2026-12-12-abc-ai-retro.md` (styl C2 „Pulpit”),
`marketing/content/research/2026-12-12-problemy-klientow-per-branza.md` (sceny S1–S18, origin/main @ 12.12).
Słowa MK (12.12): *„na razie chcemy same pomysły”*. Ten plik to pomysły, a próbka sprawdza tylko styl i technikę.
Do produkcji nic nie idzie bez decyzji MK.

## 1. Format serii AI.EXE

- **9:16, 30–45 s, jedno pojęcie.** Schemat składa się na oczach widza (wzór: „MCP in 40 seconds”).
- **Rytm:** hak do 3 s (pytanie wpisywane w linii poleceń `C:\FIRMA>` + nagłówek) → problem z liczbą ze źródła →
  schemat w 3–4 krokach → zasada w jednym zdaniu → „co z tego dla firmy” → CTA prowadzi do **jednej** usługi asystent-ai.
- **Styl C2 „Pulpit”:** niebieski pulpit z siatką, pasek menu `AI.EXE · Plik · Lekcje · 01/30`, okna z kropkami,
  linia poleceń VT323 z żółtym promptem, nagłówki Inter Display ExtraBold, żółty zakreślacz, pikselowe ikony na
  jasnych kafelkach, pomarańczowy przycisk CTA.
- **Technika:** HyperFrames (HTML → MP4), 0 kr za odcinek. Ikony rysowane w kodzie z map pikseli, więc nowe ikony nic nie kosztują.
  Higgsfield był potrzebny tylko na próbę: zestaw 4 ikon (`assets/style-frames/ikony-pulpit-hf.png`) potwierdza, że kierunek
  „piksel + błyszczący kafel” działa. W animacji są wersje z kodu, bo są ostrzejsze i da się je animować.
- **Nazwa:** „ABC AI” jest zajęta (notatka cmo), więc na grafikach stoi robocze **AI.EXE**.

## 2. Próbka 01: „Agent przygotowuje, Ty zatwierdzasz” (38 s)

| Czas | Scena | Treść na ekranie |
|---|---|---|
| 0–4 s | hak | `C:\FIRMA> czy AI wyśle ofertę?` → „AI wyśle ofertę za Ciebie?” → „Może. Ale **nie powinno.**” |
| 4–10,6 s | problem | Excel `zapytanie_klienta.xlsx`, licznik wierszy do 300, „300 pozycji”, „Ręczna wycena: 1–3 godziny.” |
| 10,6–18,4 s | schemat | Zapytanie → Agent przygotowuje (✓ dopasowuje pozycje, ✓ liczy ceny z cennika, ✓ pisze szkic) → **Ty zatwierdzasz** → Klient [czeka na Twoje OK] |
| 18,4–26,2 s | moment prawdy | „Agent też się myli.” Szkic oferty: „dżem morelowy → morele świeże” podświetlone, kursor klika „Popraw”, potem „Zatwierdź i wyślij”, pieczątka WYSŁANE |
| 26,2–31,8 s | zasada | „Agent przygotowuje. **Ty zatwierdzasz.**” + „Bez Twojego kliknięcia nic nie wychodzi do klienta.” |
| 31,8–38 s | dla firmy + CTA | „Twój czas idzie na **decyzję**, nie na przepisywanie 300 wierszy.” → „Agent w Twoim procesie · asystent-ai.pl” |

Scena pochodzi z S12 (zaopatrzenie statków, anonimowo): 100–300 pozycji, 1–3 h na wycenę, prototyp analityka pomylił
„dżem morelowy” z „morelą”. **Nie podaję czasu „po”**, bo w vaulcie nie ma pomiaru. Próbka jest bez lektora
(tekst + dźwięki z paczki sfx). Zgodnie z torem 7 treść docelowo idzie z głosówki MK.

## 3. Tematy AI.EXE: kolejka do wyboru

| # | Temat | Hak (3 s) | Schemat | CTA (usługa) |
|---|---|---|---|---|
| A | **Agent przygotowuje, człowiek zatwierdza** (próbka gotowa) | „AI wyśle ofertę za Ciebie?” | zapytanie → agent → Ty → klient | 3. agent w procesie |
| B | **MCP vs zapytanie do bazy** (najbliżej wzoru) | `C:\FIRMA> czy AI siedzi w mojej bazie?` | AI → MCP (drzwi z listą dozwolonych czynności) → system → tylko odpowiedź wraca; SQL „na wprost” przekreślony | 3. agent w procesie |
| C | **Moduł Open Mercato = dane + role + statusy** | „Co to właściwie jest «moduł»?” | trzy warstwy składają się w jeden klocek: tabela, kto może, w jakim jest stanie | flowbiz (nie asystent-ai) |
| D | **KSeF jako dane** | „Faktura z KSeF to nie PDF.” | XML → pola (NIP, pozycje, kwoty) → dopasowanie do indeksów → księgowanie do akceptacji | flowbiz / 3. agent w procesie |

Rekomendacja: **na 1. shorta A** (gotowa próbka, wspólny mianownik briefu 4, toru 7 i hasła asystent-ai).
**B jako drugi**, bo to dokładnie format wzoru. C i D to raczej flowbiz i wstawki do długich odcinków o Open Mercato.

## 4. Dziesięć pomysłów na shorty pod asystent-ai.pl

Każdy ma 30–45 s, styl AI.EXE, jedną scenę albo jedno pojęcie i jedną usługę w CTA. Sceny są anonimowe, liczby tylko ze źródła.

| # | Tytuł roboczy | Hak (3 s) | Scena / pojęcie | Źródło | CTA |
|---|---|---|---|---|---|
| 1 | **Cztery konta Google** | „Ile kont Google ma Twoja firma? Ta miała cztery.” | Okna kont mnożą się na pulpicie, wtyczki „ktoś poinstalował” na różnych kontach, płatne AI obok. Na końcu wszystko składa się w jedno miejsce z dostępem. | S1 (3–4 konta) | 1. audyt kont |
| 2 | **Trzy Workspace'y, wie tylko szef** | „Gdzie jest ta oferta? U szefa. Na którym koncie? Nie wiadomo.” | Mapa: 3 konta + ChatGPT + ClickUp + Slack + WhatsApp, linie do jednej osoby. Ta sama mapa po porządkach. | S18 | 1. audyt kont |
| 3 | **Płacisz za AI, a dalej przeklikujesz** | „Płacisz za trzy AI i dalej kopiujesz z Excela?” | Pojęcie: subskrypcja ≠ wdrożenie. Rachunek za narzędzia rośnie, licznik „ręcznie” stoi w miejscu. | S1 (zdanie doradcy), przekrojowo #3 (10 firm) | 1. audyt kont |
| 4 | **Klienci pytają ChatGPT i dostają bzdury** | „Twoi klienci już pytają AI o Twoją branżę.” | Czat ogólny zmyśla, asystent na wiedzy firmy (nagrania, FAQ) odpowiada ze źródłem. | S16 (100–200 nagrań) | 2. asystent, który zna firmę |
| 5 | **Kalkulację liczy system, maila piszesz Ty** | „Cenę liczy panel. Dlaczego maila piszesz ręcznie?” | Hotel: asystent składa szkic maila z bazy wiedzy, człowiek poprawia i wysyła. Cel „2 osoby → 1” jako deklaracja. | S15 | 2. asystent, który zna firmę |
| 6 | **Pierwsza w nocy, ktoś dzwoni po cennik** | „Jest pierwsza w nocy. Ktoś chce cennik.” | Powtarzalne pytania (10–12 serwisowych) obsługuje asystent, a nie budzony pracownik. | tabela branż: urządzenia wellness | 2. asystent, który zna firmę |
| 7 | **Excel na 300 pozycji** (= próbka 01) | „AI wyśle ofertę za Ciebie?” | Agent przygotowuje szkic oferty, człowiek łapie pomyłkę i zatwierdza. | S12 | 3. agent w procesie |
| 8 | **Pakiety pod usterki** | „Technik na wysokości pisze na kartce. Biuro przepisuje.” | AI czyta fiszki i zdjęcia, układa pakiet per usterka, biuro: akceptuj / odrzuć / popraw. | S8 | 3. agent w procesie |
| 9 | **Jedno zdanie na stronie** | „Musisz zmienić jedno zdanie na stronie. Ile to trwa?” | Agent zmienia stronę na polecenie, człowiek ogląda podgląd i zatwierdza („Nie wchodzę na stronę” — MK). | S2 (część o agencie) | 3. agent w procesie |
| 10 | **Kurs, a za miesiąc wszystko inaczej** | „W każdym AI ta sama funkcja nazywa się inaczej.” | Pojęcie: pamięć czatu / projekt / plik w trzech narzędziach. Jedna mapa zamiast trzech instrukcji. | S17 (obserwacje, bez treści kursu) | 4. warsztaty |

Uwagi do pomysłów:
- **#9:** hasło z planu „konkurencja zmienia stronę z AI w godzinę” nie ma pokrycia w vaulcie (research, S2), więc go nie używam.
- **#10 i S17:** to uczestniczki kursu, a nie klientki. Treści kursu nie publikujemy, biorę tylko problem.
- **#5:** RODO jest warunkiem klienta, więc short nie pokazuje danych gości, tylko szkic.
- Brakuje twardych efektów „po” (research, luki 3–4), więc żaden short nie obiecuje minut ani złotówek.

## 5. Decyzje dla MK

1. ~~**Temat 1. shorta AI.EXE:**~~ ✅ **13.12 MK: A „agent przygotowuje, Ty zatwierdzasz”** (o próbce 01: „fajny pomysł, całkiem spoko to wygląda”).
2. **Nazwa serii:** AI.EXE (robocza) czy inna z listy cmo.
3. **Głos:** próbka jest bez lektora. Docelowo głosówka MK pod animację (tor 7) czy sam tekst + muzyka?
4. **Pierwsza klatka / okładka:** dziś w klatce 0 jest tylko okno. Proponuję okładkę C2 z wycinkiem MK (jak `c2-short.png`).
5. **Scena „dżem morelowy”** z rozmowy handlowej (anonimowo): zostawiamy czy zmieniamy na wymyślony przykład?
6. **Które 3 z 10 pomysłów asystent-ai** robimy jako kolejne próbki.
