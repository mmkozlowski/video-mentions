#!/bin/zsh
# Okładki rolek 9:16 v3 (MK 13.12: „pokazać produkt / fabrykę / duży napis z przekreśleniem”): Codex image_gen (0 kr) robi
# PIONOWĄ scenę z RZECZĄ z transkryptu — bez ludzi, bez tekstu, bez logo; hasło i twarz kładzie tools/reel_cover.py.
# $1 katalog wyjścia, $2 nazwa, $3 paleta: grafit | papier, $4 opis rzeczy (scena)
D="$1"; cd "$D"; mkdir -p logs
if [[ $3 == grafit ]]; then
PAL="PALETA: ciemne grafitowe wnętrze (atrament #111C18, neutralny grafit, ZERO zielonego światła), ciepłe bursztynowe światło (#F5A623) jak lampy warsztatowe, miękka winieta."
else
PAL="PALETA: jasne dzienne wnętrze — kremowy papier (#F7F6F1), ciepła biel, jasny beż, miękkie cienie, dużo światła z okna; ZERO zielonego światła."
fi
codex exec --skip-git-repo-check -C "$D" --sandbox workspace-write - > "logs/$2.log" 2>&1 <<PROMPT
Użyj wbudowanego narzędzia image_gen (nie CLI fallback, nie pisz kodu). Wygeneruj fotorealistyczne PIONOWE zdjęcie 2:3 (1024x1536), tło okładki rolki Instagram/YouTube Shorts.
$PAL
UKŁAD: GÓRNE ok. 35% kadru = spokojne, mało szczegółowe tło (tam pójdzie duże hasło). Główny obiekt duży i czytelny w środku i dolnej części kadru (ok. 35–85% wysokości), sfotografowany z bliska, z głębią ostrości. Prawy dolny róg (ok. 40% szerokości x 25% wysokości) spokojniejszy.
W kadrze NIE MA ŻADNYCH LUDZI, twarzy ani dłoni. NIE MA ŻADNYCH NAPISÓW, liter, cyfr, logo ani znaków firmowych (etykiety i kartki puste albo z nieczytelnymi kreskami).
$4
Zapisz wynik w bieżącym katalogu jako $2.png
PROMPT
echo "done $2 $(ls -la $2.png 2>/dev/null | awk '{print $5}')"
