#!/usr/bin/env python3
"""Retencja plików wideo: jedna kopia, ostatnie wersje, Studio jako źródło prawdy (MK 16.12: „nie ma sensu trzymania
kopii, które są już trzy wersje dalej”). ADR: vault ai/decisions/2026-12-16-wideo-jeden-worktree-retencja.md.

Reguły (każda ma nazwę w logu i w podglądzie):

  versions     wspólny folder: zostają KEEP_VERSIONS najnowszych wersji archiwalnych każdego filmu, także filmów,
               których nie ma już w spisie (odcinki trzymały tak po 17 wersji, 5 GB na film)
  backups      kopie spisów `*.bak-<data>`: zostaje KEEP_BACKUPS najnowszych na plik
  worktree-dup final/samples w worktree: plik o rozmiarze identycznym z plikiem we wspólnym folderze (kopia) albo
               starszy od bieżącego pliku Studia o tej samej nazwie (wersja pośrednia) — po GRACE_DAYS
  build        wyniki renderu w build/ (packaging, rough-cuts, motion…; RENDER_DIRS): wideo i audio starsze niż
               BUILD_DAYS. Źródła storyboardów (broll-real, screens, klocki) i plany (.json/.edl/.html) zostają.
  masters      finał do wgrania na YouTube (`*-1440p-publikacja.mp4`) z worktree → `masters/` we wspólnym folderze
               (przeniesienie, nie kopia; nowszy wygrywa). Odcinek „opublikowany” w Studiu: wersje archiwalne → 1

Nigdy nie rusza: build/library i build/work (surówki części odcinków już nie ma — klipy są jedyną kopią), plików
śledzonych w gicie, bieżących plików Studia, surówek. Surówki opublikowanych odcinków tylko WYPISUJE (`--raw`):
usunięcie surówki jest nieodwracalne, więc to decyzja MK, nie automatu.

  python3 tools/media_retention.py            # podgląd: co i ile by zwolnił, per reguła
  python3 tools/media_retention.py --apply    # usuń; każda pozycja → <wspólny>/retention-log.jsonl
  python3 tools/media_retention.py --raw      # dodatkowo: surówki opublikowanych odcinków (tylko lista)
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

SHARED = Path(os.path.expanduser(os.environ.get("STUDIO_SHARED", "~/Media/flowbiz-wideo")))
STUDIO_DATA = Path(os.path.expanduser(os.environ.get("STUDIO_DATA", "~/Repo/flowbiz-ads-studio-cmo/data")))
PROJECT = Path(__file__).resolve().parent.parent
KEEP_VERSIONS = int(os.environ.get("RETENTION_KEEP_VERSIONS", "2"))
KEEP_BACKUPS = int(os.environ.get("RETENTION_KEEP_BACKUPS", "10"))
GRACE_DAYS = float(os.environ.get("RETENTION_GRACE_DAYS", "2"))
BUILD_DAYS = float(os.environ.get("RETENTION_BUILD_DAYS", "7"))
PROTECTED_BUILD = {"library", "work", "klocki", "broll-real", "screens"}   # = katalogi build/ z media_link.LINKED
# Reguła build kasuje TYLKO w katalogach wyników renderu. Pozostałe katalogi build/ trzymają źródła, na które wskazują
# storyboardy (broll-real, screens, klocki…), i nie zawsze da się je odtworzyć narzędziem tego projektu (code review 16.12).
RENDER_DIRS = {"packaging", "rough-cuts", "motion", "motion-samples", "night", "rounds", "review", "frames", "hook15",
               "board", "render-logs"}
RENDER_PREFIXES = ("covers-", "audit-")
MEDIA_SUFFIXES = {".mp4", ".mov", ".m4a", ".wav", ".mkv", ".webm", ".aac", ".mp3"}
PUBLISHED_MASTER = "__youtube-1440p-publikacja.mp4"
DAY = 86400


def shared_project(shared=None, project_name=None):
    return (shared or SHARED) / "projects" / (project_name or PROJECT.name)


def size_of(path):
    if path.is_symlink() or not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())


def older_than(path, days, now):
    return now - path.stat().st_mtime > days * DAY


# ── reguły: każda zwraca listę (ścieżka, reguła, powód) — nic nie usuwa ─────────────────────────────────────────

def prune_versions(film_dir, keep):
    """Wersje archiwalne jednego filmu ponad `keep` najnowszych (nazwy plików to znaczniki czasu, sortują się)."""
    if not film_dir.is_dir():
        return []
    files = sorted((p for p in film_dir.iterdir() if p.is_file()), key=lambda p: p.name, reverse=True)
    return [(p, "versions", f"wersja archiwalna starsza niż {keep} najnowsze") for p in files[keep:]]


def rule_versions(out, keep=KEEP_VERSIONS, keep_by_film=None):
    versions = out / "versions"
    if not versions.is_dir():
        return []
    keep_by_film = keep_by_film or {}
    found = []
    for film_dir in sorted(versions.iterdir()):
        found += prune_versions(film_dir, keep_by_film.get(film_dir.name, keep))
    return found


def rule_backups(out, shared, keep=KEEP_BACKUPS):
    found = []
    for folder in (out / "exports", shared):
        if not folder.is_dir():
            continue
        groups = {}
        for p in folder.iterdir():
            if p.is_file() and ".bak-" in p.name:
                groups.setdefault(p.name.split(".bak-")[0], []).append(p)
        for base, backups in groups.items():
            backups.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            found += [(p, "backups", f"kopia spisu {base} starsza niż {keep} najnowszych") for p in backups[keep:]]
    return found


def rule_worktree_duplicates(worktree_samples, out, now, grace=GRACE_DAYS):
    """final/samples w worktree: kopia pliku ze wspólnego folderu albo wersja starsza od bieżącej w Studiu."""
    if not worktree_samples.is_dir() or worktree_samples.is_symlink():
        return []
    studio = out / "final" / "samples"
    found = []
    for p in sorted(worktree_samples.iterdir()):
        if not p.is_file() or p.suffix.lower() not in MEDIA_SUFFIXES or not older_than(p, grace, now):
            continue
        current = studio / p.name
        # kopia = ta sama NAZWA i ten sam rozmiar (bieżący plik albo wersja tego filmu) — sam rozmiar bywa przypadkiem
        sizes = {v.stat().st_size for v in (out / "versions" / p.stem).glob("*") if v.is_file()}
        if current.exists():
            sizes.add(current.stat().st_size)
        if p.stat().st_size in sizes:
            found.append((p, "worktree-dup", "kopia pliku ze wspólnego folderu Studia"))
        elif current.exists() and current.stat().st_mtime > p.stat().st_mtime:
            found.append((p, "worktree-dup", "wersja pośrednia — w Studiu jest nowsza"))
    return found


def rule_build(build, now, days=BUILD_DAYS):
    """Wideo/audio w katalogach wyników renderu w build/ (RENDER_DIRS), starsze niż `days`. Plany i metadane zostają."""
    if not build.is_dir() or build.is_symlink():
        return []
    found = []
    for top in sorted(build.iterdir()):
        if top.name in PROTECTED_BUILD or top.is_symlink() or not top.is_dir():
            continue
        if top.name not in RENDER_DIRS and not top.name.startswith(RENDER_PREFIXES):
            continue
        for p in top.rglob("*"):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in MEDIA_SUFFIXES and older_than(p, days, now):
                found.append((p, "build", f"półprodukt w build/{top.name} (odtwarzalny z build/library)"))
    return found


def published_episodes(studio_data=None):
    """Id odcinków ze statusem „opublikowany” w Studiu (data/episodes/<id>.json) — Studio jest źródłem prawdy."""
    folder = (studio_data or STUDIO_DATA) / "episodes"
    published = set()
    for f in folder.glob("*.json") if folder.is_dir() else []:
        try:
            if json.load(open(f)).get("status") == "opublikowany":
                published.add(f.stem)
        except (OSError, ValueError):
            continue
    return published


def rule_masters(worktree_samples, out):
    """Finał do wgrania na YouTube: jedno miejsce (`masters/`) zamiast worktree, w którym go złożono."""
    if not worktree_samples.is_dir() or worktree_samples.is_symlink():
        return []
    return [(p, out / "masters" / p.name) for p in sorted(worktree_samples.glob(f"*{PUBLISHED_MASTER}")) if p.is_file()]


def published_version_limits(out, episodes):
    """Opublikowany odcinek: jedna wersja archiwalna wystarczy (finał do YouTube leży w masters/)."""
    versions = out / "versions"
    if not versions.is_dir():
        return {}
    return {d.name: 1 for d in versions.iterdir() if d.name.split("__")[0] in episodes}


# ── worktree ────────────────────────────────────────────────────────────────────────────────────────────────

def worktree_projects(project=None):
    """Ten sam projekt we wszystkich worktree repo (git worktree list) — pliki robocze każdej sesji. RETENTION_PROJECT
    wskazuje projekt w repo, gdy skrypt biegnie z kopii poza nim (retention_weekly.sh bierze narzędzia z origin/main)."""
    project = Path(os.path.expanduser(os.environ.get("RETENTION_PROJECT", project or PROJECT)))
    out = subprocess.run(["git", "-C", str(project), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True).stdout
    rel = project.relative_to(Path(subprocess.run(["git", "-C", str(project), "rev-parse", "--show-toplevel"],
                                                  capture_output=True, text=True).stdout.strip()))
    roots = [Path(line.split(" ", 1)[1]) for line in out.splitlines() if line.startswith("worktree ")]
    return [r / rel for r in roots if (r / rel).is_dir()]


# ── wykonanie ───────────────────────────────────────────────────────────────────────────────────────────────

def plan(shared=None, project_dirs=None, studio_data=None, now=None, project_name=None):
    shared = shared or SHARED
    out = shared_project(shared, project_name)
    now = now or time.time()
    episodes = published_episodes(studio_data)
    removals = rule_versions(out, keep_by_film=published_version_limits(out, episodes))
    removals += rule_backups(out, shared)
    moves = []
    for project_dir in project_dirs if project_dirs is not None else worktree_projects():
        samples = project_dir / "final" / "samples"
        moves += rule_masters(samples, out)
        moved = {src for src, _ in moves}
        removals += [r for r in rule_worktree_duplicates(samples, out, now) if r[0] not in moved]
        removals += rule_build(project_dir / "build", now)
    return removals, moves


def log(shared, entry):
    shared.mkdir(parents=True, exist_ok=True)
    with open(shared / "retention-log.jsonl", "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def apply(removals, moves, shared=None):
    shared = shared or SHARED
    at = datetime.datetime.now().isoformat(timespec="seconds")
    freed = 0
    for src, dst in moves:
        if not src.exists():
            continue
        if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:   # w masters/ jest ten sam albo nowszy
            removals.append((src, "masters", "starsza kopia finału do YouTube (bieżący w masters/)"))
            continue
        if dst.exists():
            log(shared, {"at": at, "rule": "masters", "action": "delete", "path": str(dst), "bytes": size_of(dst),
                         "reason": "zastąpiony nowszym finałem z worktree"})
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        log(shared, {"at": at, "rule": "masters", "action": "move", "path": str(src), "to": str(dst)})
    for path, rule, reason in removals:
        if not path.exists():
            continue
        size = size_of(path)
        shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
        freed += size
        log(shared, {"at": at, "rule": rule, "action": "delete", "path": str(path), "bytes": size, "reason": reason})
    return freed


def raw_report(episodes):
    """Surówki opublikowanych odcinków — tylko lista do decyzji MK."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from sources import SOURCES
    except ImportError:
        return []
    names = {ep.removeprefix("ep-") for ep in episodes}
    return [(key, path) for key, path in SOURCES.items() if key in names and Path(path).exists()]


def summarize(removals, moves):
    by_rule = {}
    for path, rule, _ in removals:
        n, size = by_rule.get(rule, (0, 0))
        by_rule[rule] = (n + 1, size + size_of(path))
    for rule, (n, size) in sorted(by_rule.items()):
        print(f"  {rule:13s} {n:5d} poz.  {size / 1e9:7.2f} GB")
    if moves:
        print(f"  {'masters':13s} {len(moves):5d} poz.  przeniesienie do masters/ (bez zmiany miejsca)")
    return sum(size_of(p) for p, _, _ in removals)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true", help="usuń (domyślnie tylko podgląd)")
    parser.add_argument("--raw", action="store_true", help="wypisz surówki opublikowanych odcinków (bez usuwania)")
    parser.add_argument("--verbose", action="store_true", help="wypisz każdą ścieżkę")
    args = parser.parse_args(argv)
    removals, moves = plan()
    if args.verbose:
        for path, rule, reason in removals:
            print(f"  [{rule}] {path} — {reason}")
        for src, dst in moves:
            print(f"  [masters] {src} → {dst}")
    total = summarize(removals, moves)
    if args.raw:
        for key, path in raw_report(published_episodes()):
            print(f"  surówka opublikowanego odcinka ({key}): {path} — usunięcie tylko na decyzję MK")
    if not args.apply:
        print(f"podgląd: {total / 1e9:.2f} GB do zwolnienia; usuń: python3 tools/media_retention.py --apply")
        return 0
    freed = apply(removals, moves)
    print(f"usunięto {freed / 1e9:.2f} GB; log: {SHARED / 'retention-log.jsonl'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
