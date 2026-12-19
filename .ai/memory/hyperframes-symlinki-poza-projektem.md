---
name: hyperframes-symlinki-poza-projektem
description: Render bez głosu/czarny = HyperFrames pominął symlinkowane media; od 0.10.52 także w ~/orca/workspaces — package.hf() dokłada --include-outside-files
metadata:
  type: project
---

`hyperframes@latest` (0.10.42, 14.12.2026) pomija media z `media/`, które są symlinkami rozwiązującymi się „poza projekt
w prywatną lokalizację”. `package.py` linkuje face.mp4 i logo, więc render z worktree w `~/Repo/video-mentions/.claude/worktrees/…`
wychodzi bez twarzy i głosu, a miks pada na braku `[0:a]`. W `~/orca/workspaces/video-mentions/<worktree>` przechodzi.

**Why:** partia nocna 14.12 — trzy bazy organiczne bez audio; diagnoza z ręcznego renderu (`[WARN] Media "face" … left out of the render`).
**Aktualizacja 19.12.2026:** od 0.10.52 render pomija media spoza projektu także w `~/orca/workspaces/…` (ep-ai-22: czarny
obraz bez dźwięku, `media_load_failed`, snapshot poprawny). `package.hf()` dokłada teraz do każdego `render`
`--include-outside-files --no-best-effort` (test `tools/test_hf_render_flags.py`), więc brak mediów zatrzymuje render.
Podejrzanie mały/szybki render → `ffprobe` (czy jest audio) i klatka z połowy, zanim szukasz winy w muzyce.

**How to apply (do 19.12):** bazy renderuj z worktree w `~/orca/workspaces/…`; jeśli musisz w `.claude/worktrees`, kopiuj media zamiast linkować.
ADR: projects/recording-library/ai/decisions/2026-12-14-rolki-noc-ciecie-z-mastera-i-symlinki-hyperframes.md · powiązane [[anim-dziedziczy-bramki-oryginalu]] · ADR `.ai/decisions/2026-12-19-odcinki-z-surowki-rough-cut-master.md`
