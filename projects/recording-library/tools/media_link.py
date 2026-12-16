#!/usr/bin/env python3
"""Jedna kopia klipów: build/library i build/work leżą we wspólnym folderze, worktree tylko linkuje (MK 16.12:
„żeby to pracowało na jednych kopiach, żeby nie było tak dużo tych kopii”). ADR: vault
ai/decisions/2026-12-16-wideo-jeden-worktree-retencja.md.

Dlaczego te dwa katalogi: build/library to klipy wycięte z surówki, a części surówek (doram.mov, vacuactiv.mov, sesja
z października) już nie ma na dysku — klipy są jedyną kopią. Do 16.12 każdy worktree miał własną (cerith 12 GB,
odcinek14 2,7 GB, …), różniące się wersjami cięć. build/work trzyma słowa finałów (final-words) do wstawek.
Reszta build/ (packaging, rendery, podglądy) zostaje lokalna i sprząta ją media_retention.py (reguła build).

Od 17.12 także b-roll spoza gita, na który wskazują storyboardy: build/broll-real, build/screens i
assets/broll/hf/video (h01–h18 z Higgsfield, MP4 poza gitem). Do 17.12 leżały tylko w worktree cerith, a inne worktree
miały na nie symlinki; po usunięciu cerith storyboardy wskazywały w próżnię. Pliki h01–h18 odzyskano z historii
Higgsfield do wspólnego folderu. stable_path() mówi, gdzie leży plik ze storyboardu niezależnie od worktree; pilnuje
tego test_storyboard_media.py.

Scalanie per KLIP (podkatalog library/<klip>), nie per plik — segments.json z jednego cięcia i master.mp4 z drugiego
dałyby niespójny klip. Wygrywa klip z nowszym plikiem w środku; przegrany idzie do logu i jest usuwany.

  python3 tools/media_link.py              # podgląd dla tego worktree
  python3 tools/media_link.py --apply      # scal do wspólnego folderu i podmień na symlinki
  python3 tools/media_link.py --check      # kod 1, gdy któryś katalog z LINKED w tym worktree nie jest symlinkiem
"""
import argparse
import datetime
import os
import shutil
import sys
from pathlib import Path

from media_retention import SHARED, log, shared_project, size_of

PROJECT = Path(__file__).resolve().parent.parent
# Ścieżki względem katalogu projektu, które w worktree są symlinkiem do wspólnego folderu.
# klocki: kopie animacji z projects/flowbiz/build, na które wskazują storyboardy („build/klocki/…”) — jedna kopia.
# broll-real, screens, assets/broll/hf/video: b-roll i nagrania ekranu ze storyboardów, MP4 poza gitem (17.12, cerith).
LINKED = ("build/library", "build/work", "build/klocki", "build/broll-real", "build/screens", "assets/broll/hf/video")
# Jednostka scalania: library/<klip> (1 poziom) — klip to całość; work/<podkatalog>/<wpis> (2 poziomy) — final-words/
# to niezależne pliki per odcinek, shorts/<short> to katalog jednego shorta. 16.12 (sesja cmo): scalanie work per wpis
# najwyższego poziomu zastąpiłoby cały final-words „nowszym” i skasowało 16 plików innych odcinków.
UNIT_DEPTH = {"build/library": 1, "build/work": 2, "build/klocki": 1, "build/broll-real": 1, "build/screens": 1,
              "assets/broll/hf/video": 1}


def linked_prefix(src):
    """Wpis LINKED, pod którym leży ścieżka ze storyboardu (względna do projektu), albo None."""
    parts = Path(src).parts
    for name in LINKED:
        n = Path(name).parts
        if tuple(parts[:len(n)]) == n:
            return name
    return None


def stable_path(src, project_dir=PROJECT, shared_root=None):
    """Gdzie naprawdę leży plik ze storyboardu: pod LINKED — we wspólnym folderze (bez względu na to, czy ten worktree
    ma już symlinki), inaczej — w projekcie (plik z gita). Ścieżka bezwzględna zostaje bez zmian."""
    if Path(src).is_absolute():
        return Path(src)
    if linked_prefix(src):
        return shared_project(shared_root or SHARED, project_dir.name) / src
    return project_dir / src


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


def merge_dir(src, shared, name, apply, shared_root, out=print):
    """Scal katalog `src` do wspólnego `shared` (jednostka wg UNIT_DEPTH) i usuń `src` (przy --apply)."""
    at = datetime.datetime.now().isoformat(timespec="seconds")
    steps = plan_merge(src, shared, UNIT_DEPTH[name]) if shared.exists() else [("move", e, shared / e.name) for e in sorted(src.iterdir())]
    counts = {k: sum(1 for s in steps if s[0] == k) for k in ("move", "replace", "drop")}
    dropped = sum(size_of(s[1]) for s in steps if s[0] == "drop") + sum(size_of(s[2]) for s in steps if s[0] == "replace")
    out(f"  {name}: {counts['move']} do przeniesienia, {counts['replace']} nowszych od wspólnych, "
        f"{counts['drop']} starszych/duplikatów → zwolni {dropped / 1e9:.2f} GB")
    if not apply:
        return
    shared.mkdir(parents=True, exist_ok=True)
    for kind, entry, target in steps:
        target.parent.mkdir(parents=True, exist_ok=True)
        if kind == "replace":
            log(shared_root, {"at": at, "rule": "link", "action": "delete", "path": str(target),
                              "bytes": size_of(target), "reason": f"zastąpiony nowszym z {entry}"})
            shutil.rmtree(target) if target.is_dir() and not target.is_symlink() else target.unlink()
        if kind in ("move", "replace"):
            shutil.move(str(entry), str(target))
        else:
            log(shared_root, {"at": at, "rule": "link", "action": "delete", "path": str(entry),
                              "bytes": size_of(entry), "reason": f"we wspólnym jest ten sam albo nowszy ({target})"})
            shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
    for folder in sorted((d for d in src.rglob("*") if d.is_dir() and not d.is_symlink()), reverse=True):
        folder.rmdir()   # zostały tylko katalogi scalane w głąb, już puste
    src.rmdir()


def relink(path, shared, shared_root):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(shared)
    log(shared_root, {"at": datetime.datetime.now().isoformat(timespec="seconds"), "rule": "link", "action": "symlink",
                      "path": str(path), "to": str(shared)})


def link(project_dir, shared_root, apply, out=print):
    """Scal <katalog z LINKED> tego projektu z <wspólny>/projects/<p>/<katalog> i podmień na symlink."""
    for name in LINKED:
        local = project_dir / name
        shared = shared_project(shared_root, project_dir.name) / name
        if local.is_symlink():
            if local.resolve() == shared.resolve():
                out(f"  {name}: symlink (OK)")
                continue
            other = local.resolve()
            if not other.exists():
                # 17.12: symlink do usuniętego worktree (cerith) — nie ma czego scalać, tylko przepiąć
                out(f"  {name}: symlink do nieistniejącego {other} — {'przepinam' if apply else 'przepnę'} na wspólny")
            else:
                out(f"  {name}: symlink do innego worktree ({other}) — scalam jego zawartość")
            if other.is_dir():
                # zawartość celu (cudzy worktree, często jedyna kopia klipów) idzie do wspólnego, a sam cel staje się
                # symlinkiem — tamten worktree dalej działa, nic nie zostaje tylko w nim
                merge_dir(other, shared, name, apply, shared_root, out)
                if apply:
                    relink(other, shared, shared_root)
            if apply:
                shared.mkdir(parents=True, exist_ok=True)
                local.unlink()
                relink(local, shared, shared_root)
            continue
        if local.exists():
            merge_dir(local, shared, name, apply, shared_root, out)
        else:
            out(f"  {name}: brak — {'tworzę symlink' if apply else 'utworzę symlink'}")
        if apply:
            shared.mkdir(parents=True, exist_ok=True)
            relink(local, shared, shared_root)


def linked(project_dir, shared_root):
    return all((project_dir / n).is_symlink() and
               (project_dir / n).resolve() == (shared_project(shared_root, project_dir.name) / n).resolve()
               for n in LINKED)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--project", type=Path, default=PROJECT, help="katalog projektu (domyślnie ten worktree)")
    args = parser.parse_args(argv)
    if args.check:
        ok = linked(args.project, SHARED)
        print(f"{', '.join(LINKED)} → wspólny folder" if ok else
              "✗ któryś z katalogów mediów to lokalna kopia albo brak symlinku: python3 tools/media_link.py --apply")
        return 0 if ok else 1
    print(f"{args.project} → {shared_project(SHARED, args.project.name)}")
    link(args.project, SHARED, args.apply)
    if not args.apply:
        print("podgląd — nic nie zmieniono; wykonaj: python3 tools/media_link.py --apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
