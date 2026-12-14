---
name: hyperframes-symlinki-poza-projektem
description: package.py --render w worktree pod ~/Repo/…/.claude/worktrees daje film bez głosu — HyperFrames pomija symlinkowane media
metadata:
  type: project
---

`hyperframes@latest` (0.10.42, 14.12.2026) pomija media z `media/`, które są symlinkami rozwiązującymi się „poza projekt
w prywatną lokalizację”. `package.py` linkuje face.mp4 i logo, więc render z worktree w `~/Repo/video-mentions/.claude/worktrees/…`
wychodzi bez twarzy i głosu, a miks pada na braku `[0:a]`. W `~/orca/workspaces/video-mentions/<worktree>` przechodzi.

**Why:** partia nocna 14.12 — trzy bazy organiczne bez audio; diagnoza z ręcznego renderu (`[WARN] Media "face" … left out of the render`).
**How to apply:** bazy renderuj z worktree w `~/orca/workspaces/…`; jeśli musisz w `.claude/worktrees`, kopiuj media zamiast linkować.
ADR: projects/recording-library/ai/decisions/2026-12-14-rolki-noc-ciecie-z-mastera-i-symlinki-hyperframes.md · powiązane [[anim-dziedziczy-bramki-oryginalu]]
