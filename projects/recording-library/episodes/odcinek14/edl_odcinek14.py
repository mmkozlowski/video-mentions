"""Lista cięć — odcinek 14 „Open Mercato w produkcji mebli: BOM” (faza 1, zgrubny montaż).

Semantyka jak w recording-library/tools/edl.py: `ranges` to przedziały [od, do) w sekundach
źródła; do klipu wchodzą słowa, których START leży w przedziale; granice cięcia dociąga
render do słów (−0,12 s przed pierwszym, +0,15 s po ostatnim).

Źródła (folder /Users/mac/Youtube Projects/27-11/):
  bom4 = kamera: hak + problem (nagrane ok. 20:41)
  bom3 = kamera: koncepcja z promptera + narracja do ekranu + zakładka klienta + granice + CTA
  E2   = ekran demo (bez dźwięku), czas_E2 = czas_bom3 − E2_OFFSET
  E3   = ekran z zakładką klienta (bez dźwięku), czas_E3 = czas_bom3 − E3_OFFSET

screen:
  None            → sama kamera (pełny kadr)
  "E2" / "E3"     → ekran zsynchronizowany z narracją + kamera w rogu
  ("E2", t0)      → ekran od t0 sekund, ciągiem (narracja czytana z promptera, nie była nagrywana do tego ekranu)
prio:
  A  rdzeń odcinka      B  dobre, do skrócenia/wycięcia przy cięciu na 12–14 min      C  zapas / rolka
"""

E2_OFFSET = 665.0   # zmierzone: „klikamy importuj” 726,9 ↔ klik 62 s; „16 na 16” 741,6 ↔ 76 s
E3_OFFSET = 1958.0  # zmierzone: powiadomienia 35:37 ↔ 3:00; nowa zakładka 35:58 ↔ 3:20

# Decyzje MK z premiera.md („Decyzje”) — przełączane dopiero po jego zgodzie (stan 09.12: brak zgody)
CUT_23 = False   # decyzja 2: wyciąć „23 zł” (rekomendacja: True + bez znacznika marker-23)
CUT_18 = False
# decyzja MK 4 (premiera.md, [21:08]): wyciąć „W następnym odcinku… Klient chce na piątek, damy radę?” — domyślnie zostaje
CUT_NEXT = False   # decyzja 10: wyciąć „18 pozycji, każda nazwana po swojemu” (rekomendacja: True)

BLOCKS = [
    dict(id="01-hak", src="bom4", screen=None, prio="A",
         # 09.12: „syste|mu” było rozcięte między dwa zakresy (58,57 | 58,63 — 60 ms zjedzone, a teaser zaczynał się od
         # „-mu”); jeden zakres w dołkach RMS. Falstart „na to, żeby na to zamówienie” wycięty jak w rolce B2 (61,27–61,78).
         # 10.12 MK v2j [1:06] „urywa nagle”: 61,78 nie było w dołku (−24 dB, ogon „żeby”) → 61,45 | 62,08 (dołki −46/−60 dB).
         # Decyzja MK 10: CUT_18 = True usuwa „18 pozycji, każda nazwana po swojemu”.
         ranges=[(28.5, 31.5, 28.5, 31.45)] + ([] if CUT_18 else [(41.7, 45.7, 41.7, 45.7)])
                + [(54.3, 61.2, 54.20, 61.45), (61.7, 95.2, 62.08, 95.23)],
         notes="Hak: Excel po niemiecku, 18 pozycji (dubel 2 — w 1. potknięcie), pytanie w wersji „do systemu”, "
               "metry tkaniny, zeszyt jednej osoby, „Dziś pokażę Ci…”, „Dane są wymyślone, ale proces prawdziwy”."),
    dict(id="02-problem", src="bom4", screen=None, prio="A",
         ranges=[(97.2, 129.2)],
         notes="Jak to wyglądało bez systemu → „od fundamentu, czyli z czego jest każdy wyrób”."),
    dict(id="03-przejscie", src="bom4", screen=None, prio="A",
         ranges=[(132.9, 142.4, 133.02, 142.75)],   # 09.12: start za stukiem w mikrofon 132,7–133,0 (MK „dziwne uderzenie” 2:15)
         notes="„Katalog, produkty końcowe, półprodukty i zestawy… zapraszam Cię na mój ekran”."),
    dict(id="04-koncepcja", src="bom3", screen=None, prio="A",
         # 09.12 (MK „dziwne cięcie, gdzie się mylę o wyrobach”): przejęzyczenie „wyboru,” wycięte w dołkach RMS
         # (450,72 | 451,72), pauza 452,9–454,1 wycięta; zakresy kamerowe → zoom-cut co cięcie (render naprzemiennie 1,04/1,12).
         # Decyzja MK 2: CUT_23 = True wycina „Materiał ma jedną sztukę, kosztuje 23 zł.” (472,52–475,56 jak w rolce B1).
         # 09.12 (B3): samo „wyrobu.” między sklejkami brzmiało jak wyrwane — zdanie kończy się na „bill of materials.”;
         # „kolorem.” do 494,06 (było 493,93 — ucinało końcówkę), start 495,45 po „…nalnie” („koloralnie” na sklejce)
         ranges=[(394.7, 450.6, 394.67, 450.72), (453.8, 461.4, 454.10, 461.62)]
                + ([(470.3, 472.4, 470.30, 472.52), (475.5, 494.0, 475.56, 494.06)] if CUT_23 else [(470.3, 494.0, 470.20, 494.06)])
                + [(495.2, 503.5, 495.45, 503.49)],
         notes="Czytane z promptera, czyste: trzy poziomy, zestaw rozbija się sam, materiały i tkaniny, "
               "⭐ „tkanina nie wchodzi do BOM-u”, „katalog: co to za wyrób; zamówienie: w czym i dla kogo”, zamek w 3 kawałkach. "
               "Wycięte „I opcjonalnie” (przeczytana didaskalia). Faza 2: B-roll z E2 (wyroby 11:20–11:40, materiały 7:30–7:50, "
               "tkaniny 10:48–11:10, poduszka 11:50–12:40). ⚠️ „23 zł na sztukę” NIE pasuje do poduszki w E2 (7,53 zł) — "
               "nie kłaść na ten ekran albo wyciąć zdanie."),
    dict(id="05-materialy", src="bom3", screen="E2", prio="B",
         ranges=[(1149.5, 1224.5)],
         notes="Na żywo: filtry, perspektywy, eksport — „klocki z Open Mercato”, „podejrzyj w modułach core i poproś agenta”."),
    dict(id="06-pola-na-start", src="bom3", screen="E2", prio="A",
         ranges=[(1224.5, 1308.5)],
         notes="⭐ Dygresja: ile pól — lepiej przewidzieć w specyfikacji niż migrować po roku; ale nie dokładaj pól na zapas. "
               "Mocny głos Mateusza; kandydat na rolkę."),
    dict(id="07-tkaniny", src="bom3", screen="E2", prio="A",
         ranges=[(1308.6, 1319.7), (1325.0, 1345.5)],
         notes="Grupy tkanin, ceny za metr. Wycięte „TK Out, jak cokolwiek to znaczyło, już nie pamiętam”."),
    dict(id="08-wyrob-i-kalkulator", src="bom3", screen="E2", prio="A",
         ranges=[(1345.5, 1430.3, 1345.53, 1430.42), (1440.9, 1471.2)],   # 09.12: koniec w dołku po „części” (1430,42), nie na znaczniku 1430,35 — MK „różne cze…”
         notes="Poduszka dekoracyjna: BOM na 1 szt., podział taśmy, ⭐ kalkulator 200 szt.: Premium ~8 tys. zł vs inna ~5 tys. "
               "„tkanina definiuje, ile to finalnie kosztuje”. ⚠️ Na ekranie BOM w połowie edycji (3 wiersze, 0,59 zł, "
               "„Niezapisane zmiany”) — w fazie 2 kadrować na tabelę zapotrzebowania."),
    dict(id="09-produkt-koncowy", src="bom3", screen="E2", prio="B",
         ranges=[(1471.3, 1527.1)],
         notes="Produkt końcowy z półproduktów, struktura wyrobu."),
    dict(id="10-import", src="bom3", screen="E2", prio="A",
         ranges=[(685.6, 726.0), (726.9, 792.0)],
         notes="⭐ Serce: wybór klienta (system uczy się pod klienta), prompty rozpoznają kolumny, klik, 16/16, "
               "rozwinięcie pozycji, tkanina „sand → piaskowa”, korekta uczy system. Wycięte „to jest na podstawie tego, żeby "
               "przetestować”. ⚠️ Brak zdania o wykresie trafności (69→93→100%) — napis w fazie 2 albo dogranie."),
    dict(id="10b-potega", src="bom3", screen="E2", prio="B",
         ranges=[(792.0, 819.5)],
         notes="„Cała potęga systemu pisanego pod Was z agentami AI…” — ogólnik, do wycięcia przy skrócie."),
    dict(id="10c-import-podsumowanie", src="bom3", screen="E2", prio="A",
         ranges=[(820.0, 837.6)],
         notes="Faza 2: wydzielone z 10, żeby w A+B ekran szedł do przodu (10 → 10b → 10c), a „niż system wykrył” domykało zdanie w 10."),
    dict(id="11-brak-dopasowania", src="bom3", screen=("E2", 1151.0), prio="A",
         ranges=[(1751.3, 1764.0)],
         notes="Czytane z promptera: „inny klient, dwie pozycje na czerwono… system nie zgaduje na siłę”. Ekran: import pliku 04 "
               "(E2 18:32 → 12/14 → czerwone wiersze)."),
    dict(id="12-zapotrzebowanie", src="bom3", screen=("E2", 158.0), prio="A",
         ranges=[(1779.4, 1793.4), (1795.5, 1806.5)],
         notes="Czytane z promptera: ile wyrobów, materiałów, metrów każdej tkaniny, godzin pracy; zakładka tkanin z naddatkiem. "
               "Ekran: dół wyniku importu (E2 2:38)."),
    dict(id="12b-cena-z-cennika", src="bom3", screen=("E2", 82.0), prio="B",
         ranges=[(1820.6, 1828.4)],
         notes="„Obok ilości cena z zamówienia i z cennika, niższą system podświetli”. Sprawdzić w fazie 2, czy na E2 widać różnicę cen."),
    dict(id="13-zamowienie-karta-etykiety", src="bom3", screen="E2", prio="A",
         ranges=[(843.2, 865.9), (889.8, 976.0)],
         notes="Zamówienie zatwierdzone (już nie bufor) → karta produkcyjna z działami → ⭐ etykiety: „do każdego produktu "
               "4 etykiety + zbiorcza na paczkę”. „Jak we wcześniejszym odcinku — podlinkuję” → karta YouTube w fazie 2."),
    dict(id="14-om-w-pudelku", src="bom3", screen="E2", prio="B",
         ranges=[(989.6, 1032.0), (1044.0, 1066.6), (1095.1, 1103.0)],
         notes="Co daje Open Mercato od ręki: zakładki zamówienia, historia wersji, korekty. Przy skrócie wyciąć albo przyspieszyć."),
    dict(id="15-logi", src="bom3", screen="E2", prio="A",
         ranges=[(1584.2, 1619.8, 1585.0, 1620.0)],
         notes="⭐ Logi audytu: „każda akcja zapisana — projektując na OM mówcie, że moduł ma zapisywać zmiany”."),
    dict(id="16-zakladka-intro", src="bom3", screen=None, prio="A",
         ranges=[(1924.0, 1950.3)],
         notes="„Klienci pytają na każdym spotkaniu: chcę wejść w kartę klienta i widzieć, co zamawia. Takiej zakładki nie ma”."),
    dict(id="17-zakladka-agent", src="bom3", screen="E3", prio="A",
         ranges=[(1966.4, 2048.3), (2069.1, 2105.7), (2158.0, 2203.4)],
         notes="Dyktuję agentowi → „agent pisze, że zakładka jest już w demie” → karta klienta PRZED → PO: zamówienia i produkty, "
               "KPI, 30/90 dni/12 mies., role. Wycięte czekanie (35:05–35:58). ⚠️ Uczciwość: dodać napis/dogranie „kod był "
               "przygotowany wcześniej, tu go włączam”. ⚠️ Terminal: rozmyć lewy panel (nazwy innych sesji), ścieżki, adres."),
    dict(id="18-granice", src="bom3", screen=None, prio="A",
         ranges=[(2217.3, 2242.7)],
         notes="„BOM to norma, a nie faktyczne zużycie… pięć wyrobów i jedna osoba — Excel wystarczy”. Dubel 2 (1. urwany)."),
    dict(id="19-cta", src="bom3", screen=None, prio="A",
         ranges=[(2249.2, 2274.2)],
         notes="Najtrudniejsza decyzja: czego do wyrobu nie wpisywać → zapowiedź „klient chce na piątek” → konsultacja. "
               "⚠️ Pada „30-minutowa konsultacja”, w prompterze było 20 min — zdecydować, co w opisie."),
]

# Zapas / kandydaci na rolki z tego materiału (nie wchodzą do zgrubnego montażu)
SPARE = [
    dict(id="Z1-karta-z-promptera", src="bom3", ranges=[(1883.6, 1899.3)],
         notes="Czysty odczyt: „Z zamówienia jednym kliknięciem karta produkcyjna… etykiety z kodem kreskowym”. Alternatywa dla 13."),
    dict(id="Z2-import-z-promptera", src="bom3", ranges=[(516.0, 555.2)],
         notes="Odczyt segmentu importu — ⚠️ mówi „17 z 18”, a ekran pokazuje 16/16: NIE kłaść na E2."),
    dict(id="Z3-naprawa-glosem", src="om1", ranges=[(329.0, 351.5), (365.8, 430.4), (453.7, 480.4)],
         notes="⭐ „Zmiana tkaniny nie zmienia ceny — naprawię to na żywo”: dyktuje agentowi regułę (tkanina premium droższa, "
               "ceny w ustawieniach tkaniny) → wynik 25/16/33 tys. Brak nagrania ekranu → rolka „za kulisami” na samej kamerze."),
    dict(id="Z4-materialy-om1", src="om1", ranges=[(23.3, 115.0)],
         notes="Krótsza wersja materiałów/perspektyw/eksportu — bez ekranu (om1 nie ma nagrania ekranu)."),
    dict(id="Z5-ai-asystent", src="bom3", ranges=[(1620.1, 1658.5)],
         notes="Asystent AI pyta o skład kompletu na huśtawkę (E2 16:00–17:10). Deal Analyzer nie zadziałał — 1658,5+ odrzut."),
    dict(id="Z6-crm-produkty", src="bom3", ranges=[(1531.0, 1576.0)],
         notes="Firmy, produkty i warianty z OM; „panel CRM upraszczam, bo momentami zbyt rozbudowany”."),
]
