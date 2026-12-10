# Bramka miniatur YouTube mierzona narzędziem (thumb_check.py)

**Data:** 2026-12-10
**Status:** ✅ wdrożone (PR draft)

## Problem

MK, 10.12: „zbuduj tę granicę i wymagania bardziej szczelnie, żebyś zawsze to przechodził”. Bramka M1–M6 dla miniatur (`~/.claude/agents/monti.md`) była sprawdzana okiem i w raporcie. Miniatury ep-bom przeszły do MK mimo za małej twarzy, za nisko położonych oczu i postaci uciętej przy krawędzi.

## Decyzja

- `tools/thumb_check.py <miniatura> <wycinek.png>` (python3.13: OpenCV, PIL, numpy) zapisuje `<miniatura>.check.json` (`{result, metrics, failed[], manual[]}`) i kończy kodem 0 (PASS), 1 (FAIL) albo 2 (zły plik).
  - **M1:** oczy na 35–40% wysokości, twarz ≥ 18% szerokości, postać ≥ 1/3 wysokości.
  - **M2:** wycinek RGBA z ≥ 5% przezroczystych i ≥ 5% kryjących pikseli.
  - **M3:** maska postaci nie dotyka lewej, prawej ani górnej krawędzi (dół wolno).
  - **M5:** skala wycinka ≤ 1,05, czyli bez powiększania.
- Położenie postaci: twarz z Haara w miniaturze i w wycinku daje skalę i przesunięcie maski alfa. Oczy z kaskady oczu, a gdy ich nie ma, 40% ramki twarzy (`eyes_estimated: true`).
- Raport (v2) zawiera `image_sha256` miniatury. Po git clone/pull czasy plików są przypadkowe, więc o tym, czy raport dotyczy tego obrazu, decyduje hash (wynik przeglądu kodu Studia).
- `tools/thumb_preview.py <katalog>` buduje `podglad.html` tylko z wariantów, które mają PASS **dla tego samego obrazu** (hash; przy starym raporcie czas pliku). Reszta jest wymieniona z nazwy i powodu, bez obrazka. Wcześniej generatora nie było: `podglad.html` powstawał ręcznie według skilla `premiera-odcinka`.
- Studio (flowbiz-ads-studio) czyta ten sam `.check.json` przy miniaturach odcinka. Bez PASS miniatura jest czerwona i nie da się jej wybrać jako finalnej.

## M4 i M6 zostają do oka

- **M4** (hasło 3–8 słów, główne słowo 12–18% wysokości, odznaki z `badges.py`) wymaga OCR i rozpoznania odznak. Pomiar wielkości słowa bez wiedzy, które słowo jest główne, dawałby fałszywe PASS.
- **M6** (dane klientów, maile, pasek adresu, „DO SPRAWDZENIA”, kwoty spoza filmu) to ocena treści, nie geometrii. Narzędzie nie odróżni prawdziwej kwoty z filmu od zmyślonej.
- Oba punkty są w `manual[]` raportu i w nagłówku podglądu. PASS narzędzia nie zwalnia z obejrzenia pełnego rozmiaru.

## Pułapki

- Narzędzie ufa podanemu wycinkowi. Cudzy wycinek (inne ubranie, inna poza) da złą maskę i fałszywe M3/M5. Oczy i szerokość twarzy liczą się z samej miniatury, więc nie zależą od wycinka.
- Ramka Haara to szerokość policzek–policzek, mniejsza niż od ucha do ucha. Próg 18% liczony na niej jest ostrzejszy niż reguła.
- Przy pierwszym pomiarze 10.12 wszystkie trzy sprawdzone miniatury (ep-bom B, ep-rezon v4 polo i bluza) dostały FAIL: oczy poza 35–40% i powiększony wycinek ×1,36–1,51.
- Test: `python3.13 -m unittest test_thumb_check` z `projects/recording-library/tools/` (syntetyczne obrazy, „twarz” = czerwony prostokąt).
