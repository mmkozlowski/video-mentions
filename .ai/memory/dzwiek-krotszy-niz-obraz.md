---
name: dzwiek-krotszy-niz-obraz
description: Render obrazu i dźwięku w JEDNYM wywołaniu ffmpeg przy kilkudziesięciu wejściach obcina ścieżkę — plik raportuje poprawną długość, a dekoduje się o sekundy krótszy
metadata:
  type: reference
---

**Najgroźniejszy błąd, jaki wyszedł w tym projekcie, bo żadne narzędzie go nie
zgłaszało.** Spot 17 miał obraz 27,47 s i metadane audio 27,44 s — a ścieżka po
zdekodowaniu miała **21,3 s**. Lektor kończył się sześć sekund przed obrazem
i mówił co innego, niż pokazywały napisy. `ffprobe` pokazywał wszystko poprawnie,
bramka `check.py` też, bo porównywała lektora ŹRÓDŁOWEGO, nie gotowego pliku.

**Przyczyna:** `compose()` renderowało obraz i dźwięk jednym wywołaniem ffmpeg
z **26 wejściami** — bazowe wideo, chrome, znak AI, ~21 warstw napisów
(`-loop 1`), lektor i podkład. Przy takim grafie ffmpeg oddawał krótszą ścieżkę.
Ten sam łańcuch filtrów audio uruchomiony na samych DWÓCH wejściach dawał
poprawne 27,4 s — sprawdzone bezpośrednio.

**Naprawa: trzy osobne wywołania.** Obraz (bez audio) → dźwięk (lektor + podkład
+ ducking) → `-c copy` mux. Komendy są przy okazji krótsze i szybsze.

**Drugi, niezależny błąd znaleziony przy tej samej okazji: `loudnorm` PODNOSI
SAMPLE RATE.** Filtr pracuje wewnętrznie w wyższej częstotliwości i taką oddaje —
z materiału 44,1 kHz wychodziło **96 kHz**, a AAC 96 kHz część dekoderów
odtwarza w złym tempie. Dokumentacja ffmpeg każe dawać po nim `aresample`.
Każdy `loudnorm` w repo ma teraz `aresample=48000`, a wyjście `-ar 48000`.
Dotyczyło to **wszystkich 27 spotów** w bibliotece.

**Kontrola, która to łapie i jest teraz w `compose()`:** po złożeniu pliku
porównaj **DŁUGOŚĆ ZDEKODOWANEJ** ścieżki (przepuść przez dekoder do wav i zmierz)
z długością obrazu; różnica ponad 0,5 s przerywa build. Nie ufaj `ffprobe` —
czyta metadane kontenera, a te potrafią być poprawne przy zepsutej ścieżce.

**Why:** to jest klasa błędu, której nie widać ani na stopklatce, ani w bramce,
ani w `ffprobe`. Widać ją wyłącznie przy odsłuchu całego spotu albo przez
zmierzenie zdekodowanej ścieżki — a przy 27 spotach nikt nie odsłuchuje wszystkich.

**How to apply:** nie renderuj obrazu i dźwięku w jednym wywołaniu, gdy wejść
jest więcej niż kilka. Po każdym `loudnorm` dawaj `aresample`. Po złożeniu spotu
mierz zdekodowaną ścieżkę, nie metadane. Pokrewne pułapki klatkażu:
[[montaz-pulapki-synchronizacji]].
