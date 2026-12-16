#!/bin/zsh
# Jedna runda poprawek odcinka przerabianego z mastera biblioteki (episode_recut) — 14.12.2026.
#
# MK 14.12: „czemu to cały czas nie przechodzi kontroli… gdzie jest wąskie gardło?”. Było: każda poprawka = 35 min
# (recut → whisper → render → składanie → B2 → B3), a błąd cięcia wychodził dopiero na końcu. Teraz najtańsze
# kontrole idą NAJPIERW i zatrzymują rundę, zanim ruszy render:
#
#   0. splice_guard (--check)  ~10 s, nowe sklejki z pamięci podręcznej — krawędzie w ciszy, zgubione słowa
#   1. recut + transkrypcja mastera + przeliczenie storyboardu/teasera (z ochroną przed podwójnym przeliczeniem)
#   2. render 16:9 → składanie z wstawkami
#   3. B1 edge_check → B2 qa_review → B3 qa_independent
#
# Użycie:  tools/episode_round.sh ep-vacuactiv            # pełna runda
#          tools/episode_round.sh ep-vacuactiv --check    # tylko krok 0 (sekundy)
set -u
cd "$(dirname "$0")/.."
clip=$1; mode=${2:-}
PY=/opt/homebrew/bin/python3.13
L=build/rounds/$clip; mkdir -p $L
F=build/library/$clip
f=final/samples/${clip}__youtube-F--with-inserts.mp4
step() { echo "== $1 $(date +%T)"; }

step "0 sklejki (splice_guard)"
$PY tools/episode_recut.py $clip --check > $L/check.log 2>&1; rc=$?
grep -E "^   [✗⚠]|^[✓✗]" $L/check.log | cut -c1-400
[ $rc -ne 0 ] && { echo "✗ STOP: popraw cięcia (albo wyjątek guard_ok po odsłuchu) — render nie ruszył"; exit 1; }
[ "$mode" = "--check" ] && exit 0

step "1 recut"
cp $F/mapa.json $F/mapa-prev.json
$PY tools/episode_recut.py $clip 2>&1 | grep -E "⚠|→" | tail -3
ffmpeg -v error -y -i $F/master.mp4 -ac 1 -ar 16000 $L/master.wav
mlx_whisper $L/master.wav --model mlx-community/whisper-large-v3-turbo --language pl --word-timestamps True \
  --output-format json --output-dir $L >/dev/null 2>&1
$PY tools/master_words.py $L/master.json $F/master.mp4 $F/words.json
$PY tools/episode_remap.py $clip $F/mapa-prev.json

step "2 render"
python3 tools/package.py $clip --format youtube --palette F --render > $L/render.log 2>&1
grep -q "→ ${clip}__youtube-F.mp4" $L/render.log || { echo "✗ STOP: render nie powstał"; grep -E "nie ma słowa|Error|✗" $L/render.log | head -5; exit 1; }
python3 tools/assemble_episode.py $clip > $L/assemble.log 2>&1 || { echo "✗ STOP: składanie"; tail -5 $L/assemble.log; exit 1; }

step "3 B1"
python3 tools/edge_check.py $clip > $L/b1.log 2>&1; grep -E "^✓|^✗" $L/b1.log | head -3
step "3 B2"
$PY tools/qa_review.py $clip --file $f > $L/b2.log 2>&1; grep -E "^✓|^✗|^   [A-Z] " $L/b2.log | cut -c1-600
step "3 B3"
$PY tools/qa_independent.py $clip --file $f > $L/b3.log 2>&1; grep -E "^✓|^✗|^   [A-Z] " $L/b3.log | cut -c1-900
step koniec
