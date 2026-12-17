#!/usr/bin/env python3
"""Przeróbka odcinka z mastera biblioteki, gdy surówki nie ma na dysku (14.12, ep-vacuactiv).

VacuActiv cięto 23.11 bez surówki na tej maszynie — fillers.py nie widział sygnału, więc „eee/yyy” i powtórki
zostały w odcinku (build_clips.py, uwaga z 08.12). Źródłem jest master v1 (już z korektą koloru, 1280×720),
zarejestrowany w sources.py jako osobne źródło. Cięcia podajemy w czasie TEGO mastera; każda krawędź dociąga się
do najcichszego miejsca w ±SNAP s (RMS co 20 ms), żeby nie ciąć w głosce.

Wynik w build/library/<id>/: master.mp4 (bez drugiej korekty koloru), words.json, splices.json, recipe.json,
mapa.json (stary czas → nowy, do przeliczenia teasera i kotwic liczbowych) + wpis w data/external-clips.json.

  python3 tools/episode_recut.py ep-vacuactiv            # cięcia z CUTS niżej
  python3 tools/episode_recut.py ep-vacuactiv --dry      # tylko zakresy i czas
  python3.13 tools/episode_recut.py ep-vacuactiv --check # sklejki przed renderem (sekundy; kod 1 = popraw cięcia)
"""
import json
import sys

import cut
import splice_guard
from fillers import MIN_PIECE, levels, subtract
from sources import DATA, LIBRARY

SNAP = 0.2

PLANS = {
    # 16.12 (uwaga MK 01.12 do v14: „mówię tutaj o po południowej, ale nie kończę tego zdania i finalnie odwołuję się
    # i tak do nadmorskich miejscowości”). Czas mastera v1 (23.11). Falstart „albo południowo tutaj, albo na każdej
    # nadmorskiej miejscowości,” wycięty w całości; zostaje „specyficzna, że dla każdej nadmorskiej miejscowości,
    # każdy, jak dobrze wiecie, każdy wzór…”. Krawędzie z RMS: 249,65 w przerwie „miejscowości|albo” (−49 dB przy
    # mowie −26 dB, ciszy < −55 dB nie ma — mowa ciągła), 255,55 w ciszy 255,19–255,73 (−79 dB) przed „każdy”.
    # Test sklejki (z podpowiedzią wypełniaczy i bez): „…nadmorskiej miejscowości, | każdy, jak dobrze wiecie…”.
    "ep-8-wdrozen": dict(
        # 16.12: źródło = master po wstawce zdania z zajawki (master_insert.py, 810 s); czasy w tym masterze.
        # Uwagi B2/B3 na v16.12 sprawdzone oknami z podpowiedzią wypełniaczy, RMS i testem sklejki (z podpowiedzią i bez).
        source="8wins", title="8 wdrożeń Open Mercato — co dały firmom", origin_words="words-ins.json",
        cuts=[
            (23.10, 23.79, "! pierwsze „najczęściej,” (dołki −59 / −49 dB)"),
            (176.95, 178.60, "! „zanim ta, eee,” — zostaje „zanim się do niej zabraliśmy, odkopaliśmy” (cisza −67 / −78 dB)"),
            (182.62, 183.21, "! „która, która,” — zostaje „która to była” (dołki −56 / −57 dB)"),
            (213.45, 215.20, "! porzucone „do tego klienta… mmm” — zostaje „I w tym przypadku polegało to na tym” (MK 15.11 3:36; cisza −59 / −84 dB)"),
            (257.40, 258.20, "! „yyy” w rozciągniętym „dopasowaliśmy” (cisza −78 / −72 dB)"),
            (268.54, 269.46, "! „podobnym, w” — zostaje „w podobnym” (cisza −67 / −76 dB)"),
            (277.09, 278.60, "! „to, eee, eee,” — zostaje „AI dopasowuje w 95%” (cisza −66 / −71 dB)"),
            (338.35, 339.20, "! „o, o tutaj,” — zostaje „opiera się też o AI” (cisza −73 / −54 dB)"),
            (342.88, 343.74, "! pierwsze „podobne,” (cisza −82 / −86 dB)"),
            (404.10, 404.55, "! „eee” po „tak?” przed „Więc” (cisza −69 dB)"),
            (618.80, 620.30, "! „składania zamówień, eee,” — zostaje jedno „składania zamówień za klienta” (cisza −78 / −71 dB)"),
            (693.20, 694.62, "! „tego, u tego, u” — zostaje „nauka i wdrożenie tego kierownika produkcji” (hook; dołki −51 / −62 dB)"),
            # B2 16.12 runda 3 (czas v2 → master-ins przez mapa.json; test sklejki z podpowiedzią i bez)
            (178.62, 179.08, "! „eee” po „zabraliśmy,” przed „odkopaliśmy” (cisza −79 / −70 dB)"),
            (484.69, 485.37, "! „yyy” przed „Nieraz” (cisza −78 dB)"),
            (527.07, 528.59, "! „eee, eee” w rozciągniętym „księgowych” (cisza −79 / −72 dB)"),
        ],
    ),
    "ep-rezon": dict(
        source="rezonm", title="Pamiątki znad morza: system B2B", origin_words="words-v1.json",
        guard_ok=[
            (249.65, "mowa ciągła „miejscowości|albo”: krawędź w przerwie −49 dB (mowa −26 dB), test sklejki 16.12 "
                     "czyta „miejscowości, | każdy” bez urywka „al-”"),
            (371.10, "Whisper na 2 s kontekstu pisze „Dzień dobry” (halucynacja); test sklejki 365–376 s z podpowiedzią i bez: "
                     "„handlowcowi składania zamówień, | za klienta”"),
            (331.14, "„Yyy” to podpowiedź wypełniaczy na urywku; wycinki 325,89–327,17 (v2) = „panelu administracyjnego”, "
                     "test sklejki: „systemu i | panelu …”"),
        ],
        cuts=[
            (249.65, 255.55, "! falstart „albo południowo tutaj, albo na każdej nadmorskiej miejscowości,” (MK 01.12)"),
            # B2 16.12 na v15 (wypełniacze i powtórki, sprawdzone oknami z podpowiedzią wypełniaczy, RMS i testem sklejki)
            (178.40, 179.11, "! „cały,” przed „całe wybrzeże” (cisza −66 dB / dołek −53 dB)"),
            (182.78, 184.76, "! „całe tutaj, eee, mmm,” — zostaje „w okresie zimowym całe południe Polski” (dołek −51 / cisza −73 dB)"),
            (331.14, 331.79, "! „panelu,” — zostaje „i panelu administracji, panelu klienta” (cisze −63 / −65 dB)"),
            (371.10, 373.35, "! „eee, składania zamówień” — zostaje „składania zamówień za klienta” (cisza −70 / −70 dB)"),
            # B3 16.12 na v15 (te same metody; czasy v2 + 5,90 s za 249,65)
            (31.81, 32.85, "! powtórka „i jak firma,” — zostaje „jak firma pracuje, w jakiej jest firma kondycji” (cisze −63 / −59 dB)"),
            (173.87, 174.33, "! falstart „wejść,” przed „wsiąść” (dołek −46 / cisza −72 dB)"),
            (198.41, 198.93, "! „dopiero,” — zostaje „wiemy dopiero o tym” (dołki −42 / −50 dB)"),
            (286.70, 290.82, "! porzucone „na to, żeby firma mogła z,” — zostaje „na to, żeby handlowiec jeżdżący z tabletem…” (dołek −39 / −40 dB, bez „z”)"),
            (325.20, 326.00, "! „złą,” — zostaje „powodowały złą relację” (cisze −61 / −66 dB)"),
            (349.73, 350.25, "! „na,” przed „w biurze” (płaski garb −30 dB 0,4 s; cisza −65 / dołek −41 dB)"),
            # B2/B3 16.12 na v16 (czas v3 przeliczony na v1 przez mapa.json v3; test sklejki na v3 z podpowiedzią i bez)
            (105.66, 106.26, "! „yyy,” między „które są” a „instalowane” (płaski garb −30 dB; cisza −62 / dołek −45 dB)"),
            (115.04, 116.24, "! porzucone „ale bardzo, w” — zostaje „nie często, w większości przypadków” (cisza −62 / −65 dB)"),
            (215.83, 216.47, "! falstart „na zamówie…” po „i tyle,” (dołki −55 / −57 dB)"),
            (222.89, 224.99, "! „na, yyy, na” — zostaje „na tak zwanej pace” (garby −35 dB; dołki −56 / −58 dB)"),
            (255.71, 256.04, "! pierwsze „każdy,” przed „jak dobrze wiecie” (cisza −79 / dołek −44 dB)"),
            # B2/B3 16.12 runda 4 (czas v4 → v1 przez mapa.json; test sklejki z podpowiedzią i bez)
            (10.75, 11.6, "! „Yyy,” po „na kartce.” (garb −28 dB; cisza −75 / −80 dB)"),
            (112.19, 116.29, "! „często i głównie, może nawet nie często,” — zostaje „problem, który w większości przypadków rozwiązujemy” (cisza −77 / −84 dB)"),
            (210.31, 211.11, "! „yyy” schowane w rozciągniętym „handlowiec” (cisza −78 / −82 dB)"),
            (275.54, 276.25, "! „yyy” przed „nie zrobisz” (dołki −60 / −54 dB)"),
            (401.9, 404.38, "! „dla firmy i handlu,” — zostaje „zastosowanie jest dla handlu B2B” (dołki −59 / −80 dB)"),
            # B2/B3 16.12 runda 5 (czas v5 → v1 przez mapa.json)
            (136.94, 137.39, "! „do niego,” — zostaje „miały do tych danych dostęp” (cięcie po sylabach: dołki −43 / −50 dB, test sklejki)"),
            # 16.12 r7: cięcie 179,54/179,57–179,80 („drugie całe”) WYCOFANE — na v1 po „cały” zaczyna się już „wybrzeże” (RMS: „cały” 179,15–179,47, dołek 179,49, „wy-” od 179,51); cięcie zjadało „wy-” i pełna transkrypcja czytała „całe całe brzeże”
            # B3 16.12 runda 6
            (261.62, 262.92, "! „swoją jakby taką” — zostaje „ma swój napis, ma indywidualne dostosowanie” (cisza −64 / −75 dB, test sklejki)"),
        ],
    ),
    "ep-vacuactiv": dict(
        source="vacum", title="Agent AI dla właściciela firmy", origin_words="words-v1.json",
        # wyjątki splice_guard (--check) po odsłuchu: (czas sklejki w źródle, co słychać naprawdę)
        guard_ok=[
            (695.50, "Whisper na 2 s: „Chagipity” = „ChatGPT”, słowo całe; sklejka w B2/B3 v9–v15 bez uwag"),
            (30.28, "17.12 wersja anonimowa: guard zapętla się na sklejce; Whisper z kontekstem (8,5–11,42 + 30,28–32,8) słyszy „do zarządzania jego firmą. Jaki był problem? Problem był taki, że…”"),
            (68.50, "„jest” to Whisper na wyciętym „yyy” (RMS: mowa 67,63–68,14 w wycięciu); zostaje „mają | ograniczony kontekst” (mowa od 68,53), całe"),
        ],
        cuts=[
            # (od, do, co) — czas mastera v1; MK 13.12: „popraw wszystko” (B2/B3 13.12 + decyzje 1–4)
            (0.00, 1.46, "„Eee,” przed „Klient zgłosił się”"),
            (67.08, 68.64, "„yyy,” przed „ograniczony kontekst”"),
            (90.20, 91.50, "„nie, nie, nie,” przed „nieosiągalne”"),
            (92.08, 93.48, "„żeby, żeby to wy-” — zostaje „żeby to wypełnić”"),
            (95.64, 96.98, "„yyy,” po „jednak,”"),
            (145.72, 147.64, "przejęzyczenie „po ten jeden problem,” — zostaje „po ten jeden prompt”"),
            (344.80, 345.48, "falstart „nie,” przed „nie udaje się”"),
            (351.74, 353.78, "„nie, nie są, eee,” — zostaje „też nie kończą się sukcesem”"),
            (354.30, 356.68, "powtórka „sukcesem. I nie kończą się” — zostaje „nie kończą się sukcesem dlatego”"),
            (374.12, 375.24, "„eee” po „powodują,”"),
            (423.90, 424.92, "powtórka „u tego, tego,” — zostaje „wdrożenie tego, u tego kierownika”"),
            (555.10, 559.32, "zdanie urwane „Dostaje też możliwość tworzenia w ogóle dla…” (decyzja 1)"),
            (576.58, 577.36, "„chce,” — zostaje „właściciel wpisuje: utwórz mi zamówienie” (decyzja 3, „SES”)"),
            (607.02, 611.88, "! „w tym wszystkim, to też powoduje, że” — zostaje „…nową ofertę.” + wstawka + „Wybranie na przykład…” (14.12 r10: cięcie z r7 wypadało w subtract)"),
            # 16.12 noc, v17 (monti, premiera 17.12): B2/B3 na v16 — wypełniacze potwierdzone na masterze v16 (Whisper na
            # wycinku + RMS co 20 ms), czas v1 ZMIERZONY na źródle (mapa-v16 bywa przesunięta o ~0,2–0,35 s — dryf renderu); krawędzie bez przyciągania.
            # 17.12, wersja anonimowa (decyzja MK „Anonimowa wg tabeli cmo”): całe zdanie o kliencie wycięte — „Jest to firma
            # z Podsłupska, która produkuje sprzęt sportowy… wysyła go na cały świat… produkowane u nas lokalnie, ale, eee, do rzeczy.”
            # (Whisper na v1 słyszy „z Podsłupska” 12,41–12,83, w transkrypcji finału ginęło). Zastępuje cięcie 29,08–29,55.
            (11.42, 30.28, "! zdanie identyfikujące klienta (branża, eksport, „u nas lokalnie”, „z Podsłupska”) — zostaje „…zarządzania jego firmą. | Jaki był problem?”; lewa w ciszy −77 dB po „firmą.”, prawa −58 dB, mowa „Jaki” od 30,40"),
            (72.63, 73.47, "! „eee,” w „mniej więcej, eee, języku” (YT 2:04, B3 D) — obie krawędzie w ciszy (−60/−81 dB)"),
            (461.99, 462.31, "! „yyy” w „do tego, yyy, żeby” (YT 7:56, B3 D) — zmierzone na v1: lewa w dołku −51 dB po „tego”, prawa −36 dB przed „ż” (462,36); „wdrożnienie” obok to przejęzyczenie MK, nie sklejka"),
            (891.85, 892.61, "! „iii” w „dzisiaj, iii, właściciel” (YT 14:36, B2 D) — zmierzone na v1: lewa w ciszy −62 dB, prawa w dołku −36 dB przed „w” (892,62–892,70)"),
        ],
        # 14.12, runda 2 — B2/B3 na v2 + przegląd mastera v2 oknami 10 s z podpowiedzią wypełniaczy (zwykły Whisper
        # wygładza powtórki). Czas mastera v2; przeliczany na v1 przez mapa-v2.json. Pominięte (brak dołka RMS,
        # cięcie urwałoby słowo): „tworzymy, tworzymy” (146 s), „dana, dana” (258 s).
        cuts_v2=[
            (48.40, 48.78, "„sobie sobie” — zostaje jedno"),
            (132.85, 133.90, "„Yyy,” przed „i oczywiście”"),
            (180.00, 180.70, "„idąc tym, idąc tym kierunku” — zostaje jedno"),
            (188.45, 189.25, "„mmm” przed „dostaliśmy dostęp”"),
            (191.24, 191.88, "! „do, do, do dysku” — zostaje „dostęp do dysku” (14.12 r5: tniemy 2. i 3. „do”, nie koniec „dostęp” — B3 słyszał „dost…”)"),
            (193.24, 193.56, "! „do, do danych” — zostaje „dostęp do danych” (j.w.)"),
            (249.30, 250.42, "„kolejne rozwiązania, kolejne rozwiązania” — zostaje raz"),
            (288.24, 289.60, "„od samej, samego sposobu” — zostaje „od samego sposobu”"),
            (338.32, 339.42, "! „Duże systemy wdrażają, wdraża się” — zostaje „Duże systemy wdraża się” (teaser z podmiotem; bez przyciągania: dołek RMS 339,5 to już „w” — B3 słyszał „zdraża”)"),
            (360.36, 361.35, "„nasza, nasze budżety” — zostaje „nasze”"),
            (370.06, 370.62, "„które, które, które by” — zostaje raz"),
            (407.86, 408.30, "„tego, tego kierownika” — zostaje raz"),
            (436.10, 437.38, "„jedną, jedną, jedną konkretną” — zostaje raz"),
            (461.62, 462.28, "„wymiany, wymiany zdań” — zostaje raz"),
            (463.44, 464.28, "„Eee.” po „wymiany zdań”"),
            (479.68, 479.95, "„dużo, dużo” — zostaje raz"),
            (501.04, 501.98, "„przed dużym systemem,” — zostaje „przed nowym systemem, przed dużym wdrożeniem”"),
            (586.75, 588.85, "„więc tutaj, yyy,” — zostaje „To też powoduje”"),
            (597.58, 598.30, "„Hermes, Hermes” — zostaje raz"),
            (626.34, 627.68, "„co najciekawsze w tym, co najciekawsze w tym wszystkim” — zostaje raz"),
            (669.68, 670.70, "„system, system” — zostaje raz"),
            (732.34, 733.60, "„na takiego, na taki, na taki serwer” — zostaje „na taki serwer”"),
            (735.50, 736.52, "„na, na, na ten profil” — zostaje raz"),
            (815.84, 816.50, "„yyy” przed „jeżeli nie mamy”"),
            (818.76, 819.20, "„yyy” przed „danych”"),
            (823.00, 823.54, "„na, na, na integrację” — zostaje raz"),
            (930.46, 931.26, "„na, na, na, na doradztwo” — zostaje raz"),
            (944.72, 945.40, "„ogromne, ogromne” — zostaje raz"),
            (964.30, 965.45, "„Mmm.” przed „Posiadanie”"),
            # 970 s „licencji, yyy, nie oznacza” — NIE ciąć: „yyy” zlewa się z „nie”, cięcie odwracało sens
            (986.34, 994.65, "zdanie bez sensu „…wstawi sobie odpowiedni przymiotnik… Pytanie, czy to przymiotnik?” (B3 C/E)"),
        ],
        # 14.12, runda 3 — B2/B3 na v3 (sprawdzone wycinkami i RMS). Czas mastera v3 (mapa-v3.json).
        # Fałszywe alarmy (bez cięcia): „wszechstronnego” ~600 s i „złożoności” ~836 s (brak sklejki), „jakiegokolwiek,
        # mmm” ~942 s (jedno długie słowo). „…nie jest możliwe” ~784 s zostaje (sens: bez fundamentów się nie da) —
        # poprawiona plansza w storyboardzie, nie mowa.
        cuts_v3=[
            (75.94, 77.84, "„narzędzia, część narzędzi,” — zostaje „przypuśćmy, duża część narzędzi”"),
            (463.42, 463.66, "„tego, tego Excela” — zostaje raz"),
            (499.18, 500.98, "„na temat etapów,” — zostaje „na temat postępów produkcji”"),
            (679.62, 682.97, "„tą, eee, pamięć kończy, tak? Ta pamięć” — zostaje „a ten plik kiedyś się kończy”"),
            (782.40, 783.66, "! „eee,” przed „nie jest możliwe” (14.12 v15: koniec 783,92 zjadał „mo-” z „możliwe” — B2 „jest źliwe”; mowa w źródle od 826,24)"),
            (903.46, 904.24, "„yyy” przed „jako Flowbiz”"),
            (963.76, 964.30, "„na, na, na dzisiaj” — zostaje raz"),
        ],
        # 14.12, runda 4 — B2/B3 na v4: wypełniacze schowane w rozciągniętych słowach, poprawki i porzucone wtrącenia.
        # Czas mastera v4 (mapa-v4.json). Bez cięcia (zdania mają sens): „i nigdy przesiadka… nie jest prosta” ~882 s,
        # „bo z ostatniej rozmowy… właściciel i osoby zarządzające mają ogromną ulgę” ~836 s.
        # 14.12, runda 5 — B2/B3 na v5. Czas mastera v5 (mapa-v5.json), krawędzie z RMS (bez przyciągania).
        # Do odsłuchu MK (bez cięcia, brak pewnych granic): drugie „eee” po „tablicę produkcyjną” ~259,6 s.
        # 14.12, runda 6 — B2/B3 (na renderze v5; render v6 padł na kotwicy „halucynować”). Czas mastera v6 (mapa-v6.json).
        # Do odsłuchu MK (bez pewnych granic): „wcześniej się wytyczne” ~42 s, „że że wybranie” ~559 s.
        # 14.12, runda 7 — B2/B3 na v7. Czas mastera v7 (mapa-v7.json). Rozdział „Obsidian + Hermes + Codex” i wstawka
        # w środku zaczynają się teraz od pełnego zdania „Wybranie na przykład… Obsidian… powoduje, że dostajesz…”
        # (B3 C: „To też powoduje” po wstawce nie miało do czego się odnieść, a przed nią wisiało samo „wszystkim.”).
        # Do odsłuchu MK: „moje wcześniej się wytyczne” ~42 s, „sprzymierzęcym” ~57 s, „dowolne zadanie pytania” ~213 s.
        # 14.12, runda 8 — B2/B3 na v8. Czas mastera v8 (mapa-v8.json). Do odsłuchu MK: „dowolne zadanie pytania” ~213 s
        # (brak dołka przed „zadanie”), „u tego, tego właściciela” ~225 s; we wstawce ins-mid (wspólny klocek, poza tym
        # odcinkiem) „Wszystkim, poczekaj” i porzucone „gdzie będziesz”.
        # 14.12, runda 9 — B2/B3 na v9. Czas mastera v9 (mapa-v9.json).
        # 15.12, v16 (brief nocny cmo, pkt 3) — tylko „eee” z czystym cięciem; sprawdzone transkrypcją sklejki
        # i RMS. Czas mastera v15 (mapa-v15.json). Reszta listy do odsłuchu = przełączniki dla MK.
        cuts_v15=[
            (254.01, 254.30, "! „eee” między „produkty” a „do jednego systemu” (YT 5:07) — zostaje „wszystkie produkty do jednego systemu”"),
            (457.00, 457.72, "! „yyy” w „na, yyy, tego właściciela” (YT 8:30, B3 D) — zostaje „wpłynęło dalej na tego właściciela”"),
        ],
        # 14.12, runda 13 — B2 na v13 (nowy teaser). Czas mastera v13 (mapa-v13.json).
        cuts_v13=[
            (366.70, 367.36, "! „Eee,” po „ale miał swój sposób.” — zostaje „…swój sposób. Miał na tyle ten sposób ułożony”"),
        ],
        # 14.12, runda 11 — B2/B3 na v11. Czas mastera v11 (mapa-v11.json).
        cuts_v11=[
            (212.42, 214.30, "! przejęzyczenie „dowolne zadanie” (poprawione na „pytania”) — zostaje „nagle pytania właściciela…” (B2 E, B3 D)"),
            (387.34, 388.06, "! porzucone „I,” przed „ale nauka”"),
        ],
        cuts_v9=[
            (602.02, 602.46, "! „e,” przed „Hermes też uczy się”"),
            (640.20, 648.86, "! pomyłka z poprawką „dla takiego ChatGPT to są gigantyczne koszty… to źle tu powiedziałem, ale jakby bardzo” — zostaje „a jak wiemy, no, technicznie nie jest to możliwe” (B3 C)"),
            (903.74, 906.42, "! „jakiegokolwiek, [mmm], wykupienia go, na niego licencji” — zostaje „Posiadanie narzędzia nie oznacza, że będziemy z niego korzystać” (B3)"),
        ],
        cuts_v8=[
            (453.32, 453.58, "! „dużo, dużo z tego” — zostaje raz"),
            (540.88, 541.08, "! falstart „prz…” przed „przystępny”"),
            # (905.30, 906.10) „mmm” — WYCOFANE w r9: ucinało początek „wykupienia” (B2 E „bienia licencji”)
        ],
        cuts_v7=[
            (436.18, 436.74, "! falstart „jak coś,” — zostaje „zapytaniu się, dlaczego tak działa”"),
            # (555.82, 557.28) — zastąpione cięciem v1 607.02–611.88 (po scaleniu przykrywało „wy-” z „wybranie”)
            (805.54, 805.86, "! kawałek ciszy 0,32 s między sklejkami (B2 G) — „problemu, rozwiązanie”"),
        ],
        cuts_v6=[
            (556.00, 556.94, "! „eee” przed „w tym wszystkim, to też powoduje”"),
            (430.14, 431.02, "! „mmm” po „kilka godzin, tak?”"),
            (638.96, 641.30, "! wtrącenie „narzędzie, rabadzisz system,” (B3 E: bełkot bez wyjaśnienia) — zostaje „system typu ChatGPT musi odnieść się”"),
            (809.70, 810.74, "! „eee” przed „rozwiązanie, które daje dużą ulgę”"),
        ],
        cuts_v5=[
            (258.00, 258.50, "! „Eee,” po „do jednego systemu,” — zostaje „całą tablicę produkcyjną”"),
            (311.16, 311.64, "! „co, co, co na co dzień” — zostaje raz"),
            (653.12, 653.42, "! „to, to, to źle” — zostaje raz"),
            (688.20, 688.62, "! „Tak, eee, w przypadku Obsidiana” — zostaje „Tak, w przypadku”"),
        ],
        cuts_v4=[
            (97.14, 97.72, "„yyy” po „haucynować,”"),
            (143.12, 143.74, "„tworzymy, tworzymy” — zostaje raz"),
            (173.34, 174.06, "„jak to dalej, to” — zostaje „Kto wie, w jakim kierunku to dalej pójdzie”"),
            (234.06, 235.04, "„jak,” — zostaje „brief tego, co się w firmie wydarzyło”"),
            (249.85, 251.10, "„jak się to, jak,” — zostaje „ślad, w jakim jest dana produkcja”"),
            (251.88, 252.24, "„dana, dana” — zostaje raz"),
            (253.38, 253.82, "„Yyy,” przed „Nagle”"),
            (283.82, 285.26, "„która była kierownikiem,” — zostaje „osoby, która jest kierownikiem produkcji”"),
            (456.84, 460.10, "„Excel, który, przepraszam, nie Excel, tylko” — zostaje „jeden do jednego PDF”"),
            (512.22, 513.54, "! „mmm” przed „oferty” (14.12 r7: wcześniej 510,34–511,26 ucinało „generowania” — B3 „możliwość… oferty”)"),
            (518.30, 518.74, "„dużego, dużego znaczenia” — zostaje raz"),
            (611.22, 611.80, "porzucone „On,” — zostaje „Dlatego, że pamięć…”"),
            (693.05, 697.00, "porzucone „gdzie system się, typowe,” — zostaje „RAM, że tak powiem, pamięci…”"),
            (722.55, 724.36, "„Jak sobie zobaczysz za chwilę, ci tutaj też w świetle” (zapowiedź bez pokazu)"),
            (830.60, 832.96, "„które jest rozwiązaniem,” — zostaje „Rozwiązanie, które daje dużą ulgę”"),
        ],
    ),
}


def snap(t, forward):
    """Krawędź cięcia w PRAWDZIWEJ ciszy w ±SNAP wokół t (splice_guard). 14.12 v14: „najcichsze okno 20 ms” trafiało
    w dołek między sylabami (−48 dB w „możliwe” przy mowie −25 dB) i cięcie zjadało „mo-”. Brak ciszy → t bez zmian,
    a --check zgłosi krawędź w mowie."""
    if "--old-snap" in sys.argv:
        rows = levels(PLAN["source"], max(0.0, t - SNAP), t + SNAP)
        return round(min(rows, key=lambda r: (r[1], abs(r[0] - t)))[0], 3) if rows else t
    return splice_guard.snap_to_silence(cut.SOURCES[PLAN["source"]], t, reach=SNAP)[0]


def remap(t, ranges):
    """Czas starego mastera → nowy (None, gdy t wycięte)."""
    acc = 0.0
    for a, b in ranges:
        if a <= t <= b:
            return round(acc + t - a, 3)
        acc += b - a
    return None


def unmap(t, ranges):
    """Czas nowego mastera → stary (odwrotność remap)."""
    acc = 0.0
    for a, b in ranges:
        if t <= acc + (b - a):
            return round(a + t - acc, 3)
        acc += b - a
    return ranges[-1][1]


if __name__ == "__main__":
    clip_id = sys.argv[1]
    PLAN = PLANS[clip_id]
    folder = LIBRARY / clip_id
    old_words = json.load(open(folder / PLAN["origin_words"]))
    total = float(cut.subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      str(cut.SOURCES[PLAN["source"]])], capture_output=True, text=True).stdout)
    cuts = list(PLAN["cuts"])
    if PLAN.get("cuts_v2"):   # runda 2: czas mastera v2 → v1 (mapa-v2.json = zakresy v1 zachowane w v2)
        old_ranges = json.load(open(folder / "mapa-v2.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v2"]]
    if PLAN.get("cuts_v15"):   # 15.12: czas mastera v15 → v1 (mapa-v15.json)
        old_ranges = json.load(open(folder / "mapa-v15.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v15"]]
    if PLAN.get("cuts_v13"):   # runda 13: czas mastera v13 → v1 (mapa-v13.json)
        old_ranges = json.load(open(folder / "mapa-v13.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v13"]]
    if PLAN.get("cuts_v11"):   # runda 11: czas mastera v11 → v1 (mapa-v11.json)
        old_ranges = json.load(open(folder / "mapa-v11.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v11"]]
    if PLAN.get("cuts_v9"):   # runda 9: czas mastera v9 → v1 (mapa-v9.json)
        old_ranges = json.load(open(folder / "mapa-v9.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v9"]]
    if PLAN.get("cuts_v8"):   # runda 8: czas mastera v8 → v1 (mapa-v8.json)
        old_ranges = json.load(open(folder / "mapa-v8.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v8"]]
    if PLAN.get("cuts_v7"):   # runda 7: czas mastera v7 → v1 (mapa-v7.json)
        old_ranges = json.load(open(folder / "mapa-v7.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v7"]]
    if PLAN.get("cuts_v6"):   # runda 6: czas mastera v6 → v1 (mapa-v6.json)
        old_ranges = json.load(open(folder / "mapa-v6.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v6"]]
    if PLAN.get("cuts_v5"):   # runda 5: czas mastera v5 → v1 (mapa-v5.json)
        old_ranges = json.load(open(folder / "mapa-v5.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v5"]]
    if PLAN.get("cuts_v4"):   # runda 4: czas mastera v4 → v1 (mapa-v4.json)
        old_ranges = json.load(open(folder / "mapa-v4.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v4"]]
    if PLAN.get("cuts_v3"):   # runda 3: czas mastera v3 → v1 (mapa-v3.json)
        old_ranges = json.load(open(folder / "mapa-v3.json"))["ranges"]
        cuts += [(unmap(a, old_ranges), unmap(b, old_ranges), why) for a, b, why in PLAN["cuts_v3"]]
    # „!” na początku opisu = krawędzie bez przyciągania do ciszy (gdy najcichsze miejsce leży już w następnym słowie)
    spans = sorted((a, b, why) if why.startswith("!") else (snap(a, False) if a > 0 else 0.0, snap(b, True), why)
                   for a, b, why in cuts)
    for a, b, why in spans:
        print(f"  ✂ {a:8.2f}–{b:8.2f} ({b - a:4.2f} s)  {why}")
    # 14.12 (r10): subtract() pomija cięcie, które zostawiłoby kawałek < MIN_PIECE — przy cięciu tuż obok poprzedniego
    # wypadało ono po cichu w całości. Cięcia bliżej siebie niż MIN_PIECE łączymy w jedno.
    merged = []
    for a, b, _ in spans:
        if merged and a - merged[-1][1] < MIN_PIECE:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    ranges = subtract([(0.0, round(total, 3))], merged)
    kept = lambda t: any(x < t < y for x, y in ranges)
    lost = [(a, b, why) for a, b, why in spans if kept((a + b) / 2)]
    for a, b, why in lost:
        print(f"  ⚠ cięcie NIE weszło (kawałek < {MIN_PIECE} s przy krawędzi): {a:.2f}–{b:.2f} {why}")
    ranges = [r for r in ranges if r[1] - r[0] > 0.05]
    new_total = sum(b - a for a, b in ranges)
    print(f"{clip_id}: {total:.1f} s → {new_total:.1f} s, zakresów {len(ranges)}")
    if "--check" in sys.argv:   # szybka kontrola sklejek PRZED renderem: krawędzie w ciszy (RMS) + odsłuch połączeń
        source = cut.SOURCES[PLAN["source"]]
        joins = splice_guard.joins_of(ranges)
        problems = splice_guard.edges(source, joins)
        heard, fresh = splice_guard.listen(source, joins, folder / "splice-guard.json")
        print(f"  odsłuch: {len(joins)} sklejek, nowych {fresh} (reszta z pamięci podręcznej)")
        problems = splice_guard.accept(problems + heard, PLAN.get("guard_ok", []))
        sys.exit(splice_guard.report(problems, clip_id))
    if "--dry" in sys.argv:
        sys.exit(0)
    cut.COLOR_GRADE = "null"   # master v1 ma już korektę koloru
    clip = {"source": PLAN["source"], "ranges": ranges}
    cut.render(clip, "master", folder / "master.mp4")
    json.dump(cut.words_in(old_words, ranges), open(folder / "words.json", "w"), ensure_ascii=False, indent=0)
    joins = [round(sum(b - a for a, b in ranges[:i]), 3) for i in range(1, len(ranges))]
    json.dump(joins, open(folder / "splices.json", "w"))
    json.dump(clip, open(folder / "recipe.json", "w"))
    json.dump({"ranges": ranges, "cuts": [[a, b, w] for a, b, w in spans]}, open(folder / "mapa.json", "w"),
              ensure_ascii=False, indent=1)
    reg = DATA / "external-clips.json"
    entries = {x["id"]: x for x in json.load(open(reg))}
    # 16.12: odcinek złożony jako kompilacja (np. ep-8-wdrozen po master_insert) nie ma wpisu w clips.json
    base = next((c for c in json.load(open(DATA / "clips.json")) if c["id"] == clip_id), None) or entries[clip_id]
    entries[clip_id] = {**base, "source": PLAN["source"], "ranges": ranges, "duration": round(new_total, 3),
                        "splices": len(joins), "origin": "tools/episode_recut.py (master v1 — surówki brak na dysku)",
                        "parent": f"{clip_id} (master v1 z 23.11)"}
    reg.write_text(json.dumps([entries[k] for k in sorted(entries)], ensure_ascii=False, indent=1) + "\n")
    print(f"✓ {folder / 'master.mp4'}")
