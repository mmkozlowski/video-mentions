#!/bin/bash
# Retencja plików wideo raz w tygodniu (launchd: launchd/pl.flowbiz.video-retention.plist).
# Narzędzia bierze z origin/main, nie z checkoutu: ~/Repo/video-mentions bywa nieaktualny albo brudny,
# a worktree sesji mają swoje gałęzie. Reguły i log: tools/media_retention.py.
set -euo pipefail
REPO="${VIDEO_REPO:-$HOME/Repo/video-mentions}"
PY="${PYTHON:-/opt/homebrew/bin/python3.13}"
TMP="$(mktemp -d -t video-retention)"
trap 'rm -rf "$TMP"' EXIT
git -C "$REPO" fetch -q origin main
git -C "$REPO" archive origin/main projects/recording-library/tools | tar -x -C "$TMP"
echo "== $(date '+%F %T') retencja z origin/main $(git -C "$REPO" rev-parse --short origin/main)"
RETENTION_PROJECT="$REPO/projects/recording-library" "$PY" "$TMP/projects/recording-library/tools/media_retention.py" --apply   # bez --raw: sprawdza ~/Downloads, a launchd w chronionym folderze = okienko zgody macOS (vault ADR 2026-12-16-zaciecie-rady-orca)
