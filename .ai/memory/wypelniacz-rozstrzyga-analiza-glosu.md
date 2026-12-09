---
name: wypelniacz-rozstrzyga-analiza-glosu
description: Czy „yyy” z transkrypcji z podpowiedzią jest w nagraniu, rozstrzyga analiza głosu (f0, ZCR) i test wycięcia, nie kolejna transkrypcja
type: feedback
---
Transkrypcja z podpowiedzią wypełniaczy (`filler_scan.PROMPT`) zapisuje „yyy” i tam, gdzie jest, i tam, gdzie
Whisper je sobie dopowiada — a przesuwanie okna nic nie rozstrzyga (v1 i i1 09.12: „yyy” w każdym oknie od 0 do 5 s
wcześniej). Rozstrzyga sygnał w pliku końcowym, okna 40 ms:

- **wypełniacz** = równy dźwięczny dźwięk (autokorelacja ≥ 0,7, stałe f0 ±10 Hz, ZCR < 700) ≥ 150 ms **bez wybuchu
  spółgłoski przed nim**; następne słowo zaczyna się dopiero po nim (v1: 7,18–7,44 s, f0 ≈ 124 Hz, „krótko” od
  wybuchu „k” przy 7,50),
- **końcówka słowa** = szum o wysokim ZCR (s, sz, c: 3500–5700) — to nie „yyy” (v1 „-scy” 6,70–7,04),
- **test wycięcia**: sklej plik bez podejrzanego kawałka (`splice.sh`) i transkrybuj z podpowiedzią — jeśli „yyy”
  znika, a sąsiednie słowa zostają całe, to był wypełniacz.

**Why:** 09.12 B2 zgłaszał D w v1 i i1, które MK zatwierdził. Przy „fałszywym alarmie” kusiło podniesienie progu,
a w obu rolkach zawahanie było naprawdę — podniesiony próg zgubiłby prawdziwe D w nowych rolkach.

**How to apply:** trop D w rolce zatwierdzonej przez MK → analiza głosu; prawdziwy → zostaje (wyjątek D „nie blokuje
wstecz”, `ACCEPTED` w `qa_regression.py`), nieprawdziwy → poprawka progu z przypadkiem w regresji. Granice okien
`filler_text` stawiaj w najcichszym miejscu obwiedni (`qa_review.quietest`), nie w przerwie Whispera.
Powiązane: [[whisper-krotki-wycinek-zmysla-slowa]], [[baza-bledow-ciecia]].
