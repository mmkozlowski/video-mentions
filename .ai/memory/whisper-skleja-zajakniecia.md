---
name: whisper-skleja-zajakniecia
description: Whisper nie pokazuje powtórzeń i falstartów — skleja je w jedno długie słowo; łap je po długości słowa i transkrypcji wycinka
metadata:
  type: feedback
---

Whisper large-v3-turbo skleja zająknięcie w jedno rozciągnięte słowo („ale nie, ale nie w” → „ale w” z „w” trwającym 1,9 s;
„czyli dyktować… czyli dyktowania” → „dyktowania” 2,2 s). Transkrypcja całego gotowego pliku też go nie pokaże.

**Why:** MK 01.12: „w 0:10 mówię ale nie, ale nie — musisz takie rzeczy wyłapywać”. Trzy rolki z TOP 10 poszły do odsłuchu z zająknięciami.

**How to apply:** po transkrypcji szukaj słów > 0,8 s i > 0,35 s + 0,09 s/znak z > 0,6 s mowy; każde przepuść przez transkrypcję
wycinka w połówkach (0,5–1 s) i obwiednię RMS, wytnij pierwszą próbę w dołku sygnału, gotowy plik sprawdź jeszcze raz wycinkiem.
Wolne słowa krótkie („jedno Jedno”) widać po prostu w tekście — czytaj transkrypt przed eksportem. ADR:
`projects/recording-library/ai/decisions/2026-12-01-standard-rolek-ikony-przejscia-zajakniecia.md`. Zob. [[pauza-w-zdaniu-to-zaciecie]].
