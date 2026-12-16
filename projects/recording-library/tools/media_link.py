#!/usr/bin/env python3
"""Jedna kopia klipów: build/library i build/work leżą we wspólnym folderze, worktree tylko linkuje (MK 16.12:
„żeby to pracowało na jednych kopiach, żeby nie było tak dużo tych kopii”). ADR: vault
ai/decisions/2026-12-16-wideo-jeden-worktree-retencja.md.

Dlaczego te dwa katalogi: build/library to klipy wycięte z surówki, a części surówek (doram.mov, vacuactiv.mov, sesja
z października) już nie ma na dysku — klipy są jedyną kopią. Do 16.12 każdy worktree miał własną (cerith 12 GB,
odcinek14 2,7 GB, …), różniące się wersjami cięć. build/work trzyma słowa finałów (final-words) do wstawek.
Reszta build/ (packaging, rendery, podglądy) zostaje lokalna i sprząta ją media_retention.py (reguła build).

Scalanie per KLIP (podkatalog library/<klip>), nie per plik — segments.json z jednego cięcia i master.mp4 z drugiego
dałyby niespójny klip. Wygrywa klip z nowszym plikiem w środku; przegrany idzie do logu i jest usuwany.

  python3 tools/media_link.py              # podgląd dla tego worktree
  python3 tools/media_link.py --apply      # scal do wspólnego folderu i podmień na symlinki
  python3 tools/media_link.py --check      # kod 1, gdy library/work w tym worktree nie są symlinkami (do skryptów)
"""
import argparse
import datetime
import os
import shutil
import sys
from pathlib import Path

from media_retention import SHARED, log, shared_project, size_of

PROJECT = Path(__file__).resolve().parent.parent
LINKED = ("library", "work")
# Jednostka scalania: library/<klip> (1 poziom) — klip to całość; work/<podkatalog>/<wpis> (2 poziomy) — final-words/
# to niezależne pliki per odcinek, shorts/<short> to katalog jednego shorta. 16.12 (sesja cmo): scalanie work per wpis
# najwyższego poziomu zastąpiłoby cały final-words „nowszym” i skasowało 16 plików innych odcinków.
UNIT_DEPTH = {"library": 1, "work": 2}


def newest_mtime(path):
    if path.is_file():
        return path.stat().st_mtime
    times = [p.stat().st_mtime for p in path.rglob("*") if p.is_file() and not p.is_symlink()]
    return max(times, default=path.stat().st_mtime)


def plan_merge(local, shared, depth=1):
    """Dla każdego wpisu local/<x> na głębokości jednostki: 'move' (nie ma go we wspólnym), 'replace' (lokalny nowszy),
    'drop' (wspólny nowszy albo ten sam). Katalogi płytsze niż jednostka scalane są w głąb, nie w całości."""
    steps = []
    for entry in sorted(local.iterdir()):
        target = shared / entry.name
        if not target.exists():
            steps.append(("move", entry, target))
        elif depth > 1 and entry.is_dir() and not entry.is_symlink() and target.is_dir():
            steps += plan_merge(entry, target, depth - 1)
        elif newest_mtime(entry) > newest_mtime(target):
            steps.append(("replace", entry, target))
        else:
            steps.append(("drop", entry, target))
    return steps


def link(project_dir, shared_root, apply, out=print):
    """Scal build/<library|work> tego projektu z <wspólny>/projects/<p>/build/<…> i podmień na symlink."""
    at = datetime.datetime.now().isoformat(timespec="seconds")
    for name in LINKED:
        local = project_dir / "build" / name
        shared = shared_project(shared_root, project_dir.name) / "build" / name
        if local.is_symlink():
            state = "OK" if local.resolve() == shared.resolve() else f"inny cel: {os.readlink(local)}"
            out(f"  build/{name}: symlink ({state})")
            if apply and local.resolve() != shared.resolve():
                if not shared.exists():   # cel starego linku (cudzy worktree) staje się kopią wspólną
                    shared.parent.mkdir(parents=True, exist_ok=True)
                    shared.mkdir()
                local.unlink()
                local.symlink_to(shared)
            continue
        if not local.exists():
            out(f"  build/{name}: brak — {'tworzę symlink' if apply else 'utworzę symlink'}")
        else:
            steps = plan_merge(local, shared, UNIT_DEPTH[name]) if shared.exists() else [("move", e, shared / e.name) for e in sorted(local.iterdir())]
            counts = {k: sum(1 for s in steps if s[0] == k) for k in ("move", "replace", "drop")}
            dropped = sum(size_of(s[1]) for s in steps if s[0] == "drop") + sum(size_of(s[2]) for s in steps if s[0] == "replace")
            out(f"  build/{name}: {counts['move']} do przeniesienia, {counts['replace']} nowszych od wspólnych, "
                f"{counts['drop']} starszych/duplikatów → zwolni {dropped / 1e9:.2f} GB")
            if not apply:
                continue
            shared.mkdir(parents=True, exist_ok=True)
            for kind, entry, target in steps:
                target.parent.mkdir(parents=True, exist_ok=True)
                if kind == "replace":
                    log(shared_root, {"at": at, "rule": "link", "action": "delete", "path": str(target),
                                      "bytes": size_of(target), "reason": f"zastąpiony nowszym z {entry}"})
                    shutil.rmtree(target) if target.is_dir() else target.unlink()
                if kind in ("move", "replace"):
                    shutil.move(str(entry), str(target))
                else:
                    log(shared_root, {"at": at, "rule": "link", "action": "delete", "path": str(entry),
                                      "bytes": size_of(entry), "reason": f"we wspólnym jest ten sam albo nowszy ({target})"})
                    shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
            for folder in sorted((d for d in local.rglob("*") if d.is_dir() and not d.is_symlink()), reverse=True):
                folder.rmdir()   # zostały tylko katalogi scalane w głąb, już puste
            local.rmdir()
        if apply:
            shared.mkdir(parents=True, exist_ok=True)
            local.parent.mkdir(parents=True, exist_ok=True)
            local.symlink_to(shared)
            log(shared_root, {"at": at, "rule": "link", "action": "symlink", "path": str(local), "to": str(shared)})


def linked(project_dir, shared_root):
    return all((project_dir / "build" / n).is_symlink() and
               (project_dir / "build" / n).resolve() == (shared_project(shared_root, project_dir.name) / "build" / n).resolve()
               for n in LINKED)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--project", type=Path, default=PROJECT, help="katalog projektu (domyślnie ten worktree)")
    args = parser.parse_args(argv)
    if args.check:
        ok = linked(args.project, SHARED)
        print("build/library i build/work → wspólny folder" if ok else
              "✗ build/library lub build/work to lokalna kopia: python3 tools/media_link.py --apply")
        return 0 if ok else 1
    print(f"{args.project} → {shared_project(SHARED, args.project.name) / 'build'}")
    link(args.project, SHARED, args.apply)
    if not args.apply:
        print("podgląd — nic nie zmieniono; wykonaj: python3 tools/media_link.py --apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
