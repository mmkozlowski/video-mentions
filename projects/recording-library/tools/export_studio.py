#!/usr/bin/env python3
"""Spis filmów dla panelu FlowBiz Studio (~/Repo/flowbiz-ads-studio, zakładka „Filmy”).

Mateusz 12.10: panel ma czytać filmy z tego repo, bez kopiowania plików. Kontrakt ma dwa
poziomy, oba w formacie `version: 1`:

  studio-index.json (katalog główny repo)       mapa: projekty, ich serie i formaty, ścieżka do spisu
  projects/<p>/exports/studio-manifest.json     filmy projektu: plik, miniatura, ocena, hook, historia

Ścieżki w spisie są względne wobec katalogu projektu (`root`), studio podaje wyłącznie pliki
wymienione w spisie. Od 21.11 wszystko leży we WSPÓLNYM folderze (`STUDIO_SHARED`, domyślnie ~/Media/flowbiz-wideo),
nie w repo: każdy worktree/gałąź publikuje tam swoje rendery, poprzednia wersja pliku idzie do `versions/`. Decyzje i uwagi zapisuje studio u siebie (data/videos/) — to repo ich nie
dotyka. Oba pliki są odtwarzalne i lokalne (poza gitem), jak final/samples, z którego czytają.

  python3 tools/export_studio.py                 # scala filmy tego worktree z obecnym spisem
  python3 tools/export_studio.py --prune         # spis TYLKO z tego worktree (karty spoza niego znikają)
  python3 tools/export_studio.py --allow-shrink  # zgoda na spadek liczby kart o więcej niż 10%

10.12 (render szkiców z worktree zbił spis z 81 kart do 36): eksport SCALA z istniejącym spisem po kluczu karty
(w v2 też po wariancie i formacie), zamiast go nadpisywać. Karta znika tylko przy jawnym --prune albo gdy Studio ją
odrzuciło/usunięto (removed.json). Bezpiecznik: spadek liczby kart o >10% → odmowa zapisu i kod 3. Przed każdym
zapisem spisu kopia `<plik>.bak`, zapis atomowy (plik tymczasowy + rename).
"""
import argparse
import contextlib
import datetime
import fcntl
import json
import os
import shutil
import subprocess
from pathlib import Path

from assemble_short import PLAN as SHORTS_WITH_DUBS
from media_retention import KEEP_VERSIONS, prune_versions
from sources import DATA, PROJECT

REPO = PROJECT.parent.parent
FINAL = PROJECT / "final"
# 21.11 (MK: „Studio czyta z jednego miejsca, my tworzymy nowe wersje, w Studiu zaznaczam, co do usunięcia”):
# gotowe filmy wychodzą do WSPÓLNEGO folderu poza gitem, niezależnie od gałęzi i worktree. Studio czyta tylko stąd.
SHARED = Path(os.path.expanduser(os.environ.get("STUDIO_SHARED", "~/Media/flowbiz-wideo")))
OUT = SHARED / "projects" / PROJECT.name          # podział na projekty (recording-library, ppwrsmart, …)
THUMBS = OUT / "final" / "thumbs"
SAMPLES = OUT / "final" / "samples"
VERSIONS = OUT / "versions"
MANIFEST = OUT / "exports" / "studio-manifest.json"
INDEX = SHARED / "studio-index.json"
COVER_SUFFIX = "__cover.jpg"


def git_origin():
    """Skąd pochodzi render: gałąź + commit worktree, w którym go zrobiono (do historii wersji w Studiu)."""
    def run(*args):
        return subprocess.run(["git", "-C", str(PROJECT), *args], capture_output=True, text=True).stdout.strip()
    return {"branch": run("rev-parse", "--abbrev-ref", "HEAD"), "commit": run("rev-parse", "--short", "HEAD"),
            "worktree": str(REPO)}


def publish(video, origin):
    """Kopia do wspólnego folderu (APFS clone: bez dodatkowego miejsca). Poprzednia wersja → versions/<film>/."""
    target = SAMPLES / video.name
    if target.exists():
        same = target.stat().st_size == video.stat().st_size and target.stat().st_mtime >= video.stat().st_mtime
        if same:
            return None
        stamp = datetime.datetime.fromtimestamp(target.stat().st_mtime).strftime("%Y%m%d-%H%M")
        archive = VERSIONS / video.stem / f"{stamp}{video.suffix}"
        archive.parent.mkdir(parents=True, exist_ok=True)
        os.replace(target, archive)
        # 16.12 (MK: „nie ma sensu trzymania kopii, które są już trzy wersje dalej”): archiwum przycinane przy każdej
        # publikacji, a nie dopiero przy sprzątaniu — odcinki trzymały po 17 wersji (5 GB na film)
        for old, _, _ in prune_versions(archive.parent, KEEP_VERSIONS):
            old.unlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp" + target.suffix)
    if subprocess.run(["cp", "-c", "-p", str(video), str(tmp)], capture_output=True).returncode != 0:
        shutil.copy2(video, tmp)
    os.replace(tmp, target)
    return dict(origin, file=video.name, at=datetime.datetime.now().isoformat(timespec="seconds"))


def write_json(path, data):
    """Zapis atomowy — Studio może czytać spis w trakcie eksportu z innego worktree. Plik tymczasowy z PID-em,
    żeby dwa równoległe eksporty nie pisały do jednego .tmp."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with open(tmp, "w") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


SHRINK_LIMIT = 0.10   # spadek liczby kart większy niż 10% = odmowa zapisu (obejście: --allow-shrink)


class ShrinkRefused(Exception):
    """Zapis zmniejszyłby spis o więcej niż SHRINK_LIMIT — prawie zawsze eksport z niepełnego worktree."""


class UnreadableListing(Exception):
    """Spis istnieje, ale nie da się go odczytać — scalenie z „pustym” zgubiłoby wszystkie karty spoza worktree."""


def read_json(path, default):
    if not path.exists():
        return default
    try:
        with open(path) as handle:
            return json.load(handle)
    except (OSError, ValueError) as error:
        raise UnreadableListing(f"{path.name}: {error}") from error


def save_listing(path, data, keep_dated=False):
    """Spis/indeks: kopia `<plik>.bak` przed każdym zapisem, potem zapis atomowy. Gdy spis się zmniejsza, dodatkowo
    `<plik>.bak-<data>` — inaczej następny eksport nadpisałby jedyną kopię sprzed zmniejszenia."""
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".bak"))
        if keep_dated:
            stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
            shutil.copy2(path, path.with_name(f"{path.name}.bak-{stamp}-przed-zmniejszeniem"))
    write_json(path, data)


@contextlib.contextmanager
def export_lock(folder):
    """Jeden eksport naraz na wspólny folder: dwa worktree czytające ten sam spis nadpisałyby sobie karty."""
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / ".export.lock", "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def without_missing_files(cards, root):
    """Formaty, których pliku nie ma już we wspólnym folderze (studio_cleanup, przemianowanie), wypadają ze spisu;
    wariant bez formatów i karta bez wariantów też. Przy scalaniu stare wpisy nie zostają więc w nieskończoność."""
    out = []
    for card in cards:
        variants = []
        for variant in card.get("variants") or []:
            formats = [f for f in variant.get("formats") or [] if not f.get("file") or (root / f["file"]).exists()]
            if formats:
                variants.append(dict(variant, formats=formats))
        if not variants:
            continue
        card = dict(card, variants=variants)
        card["primary"] = primary_of(card)
        out.append(card)
    return out


def check_shrink(name, before, after, allow=False):
    """Odmowa, gdy po zapisie zostałoby mniej niż 90% obecnych kart. `before` = obecny spis pomniejszony o jawne
    decyzje (odrzucenia w Studiu, removed.json, pliki usunięte ze wspólnego folderu) — bezpiecznik łapie karty,
    które giną tylko dlatego, że worktree ich nie ma, a nie blokuje świadomego sprzątania."""
    if before and after < before * (1 - SHRINK_LIMIT) and not allow:
        raise ShrinkRefused(f"{name}: {before} → {after} kart (spadek o {round(100 * (before - after) / before)}% > "
                            f"{round(100 * SHRINK_LIMIT)}%). Nie zapisuję. Jeśli to zamierzone: --allow-shrink.")


def merge_by_key(existing, fresh, key, prune=False, drop=frozenset(), combine=None):
    """Scalenie list słowników po kluczu: świeży wpis zastępuje stary w tym samym miejscu (albo łączy się z nim
    przez `combine`), nowe idą na koniec. Stare wpisy spoza `fresh` zostają — chyba że `prune` albo klucz w `drop`."""
    fresh_by_key = {item[key]: item for item in fresh}
    merged, seen = [], set()
    for old in existing:
        k = old.get(key)
        if k in fresh_by_key:
            merged.append(combine(old, fresh_by_key[k]) if combine else fresh_by_key[k])
            seen.add(k)
        elif not prune and k not in drop:
            merged.append(old)
    merged += [item for k, item in fresh_by_key.items() if k not in seen]
    return merged


def primary_of(card):
    """Wariant główny: bazowy (id karty), a jeśli go nie ma — pierwszy."""
    base = next((v for v in card["variants"] if v["id"] == card["id"]), card["variants"][0] if card["variants"] else None)
    return {"variant": base["id"] if base else None, "format": base["formats"][0]["format"] if base and base["formats"] else None}


def merge_cards(existing, fresh, prune=False, drop=frozenset(), drop_variants=frozenset()):
    """Spis v2: karta po `id`, w niej wariant po `id`, w wariancie format po `format`. Worktree z częścią renderów
    (np. tylko 9:16 wariantu A) podmienia tylko to, co sam ma — reszta karty zostaje.

    `drop` = karty odrzucone/usunięte w całości; `drop_variants` = pojedyncze warianty oznaczone „odrzucony”. Te dwa
    poziomy trzeba trzymać osobno: wariant bazowy ma id karty, a jego odrzucenie nie usuwa pozostałych wariantów."""
    def combine_format(old, new):
        # okładka podpięta w Studiu (`*__cover.jpg`) przeżywa eksport — wcześniej każdy eksport wracał do klatki z filmu
        cover = old.get("thumb") or ""
        return dict(new, thumb=cover) if cover.endswith(COVER_SUFFIX) and not (new.get("thumb") or "").endswith(COVER_SUFFIX) else new

    def combine_variant(old, new):
        return dict(new, formats=merge_by_key(old.get("formats") or [], new["formats"], "format", prune, combine=combine_format))

    def combine_card(old, new):
        variants = merge_by_key(old.get("variants") or [], new["variants"], "id", prune, drop, combine_variant)
        card = dict(new, variants=variants)
        card["primary"] = primary_of(card)
        return card

    cards = []
    for card in merge_by_key(existing, fresh, "id", prune, drop, combine_card):
        variants = [v for v in card.get("variants") or [] if v.get("id") not in drop_variants]
        if not variants:
            continue   # wszystkie warianty odrzucone — karta nie ma czego pokazać
        if len(variants) != len(card.get("variants") or []):
            card = dict(card, variants=variants)
            card["primary"] = primary_of(card)
        cards.append(card)
    return cards
VERSION = 1
KIND_ORDER = ["rolka", "reklama", "zajawka", "odcinek"]


def thumbnail(video, row, target):
    """Klatka po hooku (tam widać już układ z panelem), nie czarny pierwszy kadr."""
    if target.exists() and target.stat().st_mtime >= video.stat().st_mtime:
        return
    at = min(row["duration"] * 0.4, 6.0)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                    "-vf", "scale=-2:360", "-q:v", "5", str(target)], check=True, stdin=subprocess.DEVNULL)


def video_entry(row, history, versions):
    return {
        "id": row["id"],
        "title": row["title"],
        "group": row["seriesName"],
        "kind": row["kind"],
        "format": row["format"],
        "brand": row["brand"],
        "duration": row["duration"],
        "file": f"final/samples/{row['file']}",
        "thumb": f"final/thumbs/{row['id']}.jpg",
        "hook": row["hook_text"],
        "cover": row["cover_text"],
        "cta": row["cta_text"],
        "score": row["score"],
        "grade": row["grade"],
        "rank": row["rank"],
        "scoreParts": row["parts"],
        "signals": {"firstWordSeconds": row["first_word_s"], "wordsIn3s": row["words_3s"],
                    "syllablesPerSecond": row["syl_s"], "eventsPerMinute": row["events_per_min"]},
        "predictor": row.get("predictor"),
        "history": history.get(row["id"]) or history.get(row["clip"]) or [],
        # wersje pliku we wspólnym folderze: bieżąca (gałąź, commit, data) + zarchiwizowane poprzednie
        "versions": versions.get(Path(row["file"]).stem, []),
    }


def merge_and_save(fresh_videos, fresh_cards, origin, drop, prune=False, allow_shrink=False,
                   manifest=None, manifest_v2=None, index_file=None, drop_variants=frozenset(), files_root=None):
    """Scala świeże wpisy z obecnymi spisami (v1 po id filmu, v2 po karcie/wariancie/formacie), sprawdza bezpiecznik
    i dopiero wtedy zapisuje oba spisy i indeks (każdy z .bak, atomowo). Kod 3 = odmowa, nic nie zapisane."""
    manifest, manifest_v2, index_file = manifest or MANIFEST, manifest_v2 or MANIFEST_V2, index_file or INDEX
    with export_lock(manifest_v2.parent):
        return _merge_and_save(fresh_videos, fresh_cards, origin, drop, prune, allow_shrink, manifest, manifest_v2,
                               index_file, drop_variants, files_root)


def _merge_and_save(fresh_videos, fresh_cards, origin, drop, prune, allow_shrink, manifest, manifest_v2, index_file,
                    drop_variants, files_root):
    try:
        old_v1 = read_json(manifest, {}).get("videos") or []
        old_v2 = read_json(manifest_v2, {}).get("cards") or []
        index = read_json(index_file, {"version": VERSION, "repo": "video-mentions", "projects": []})
    except UnreadableListing as error:
        if not allow_shrink:
            print(f"  ✋ nieczytelny spis ({error}). Nie zapisuję — przywróć go z .bak albo daj --allow-shrink "
                  f"(spis tylko z tego worktree).")
            return 3
        print(f"  ⚠ nieczytelny spis ({error}) — --allow-shrink: zaczynam od pustego")
        old_v1, old_v2, index = [], [], {"version": VERSION, "repo": "video-mentions", "projects": []}
    v1_drop = drop | drop_variants   # v1 ma id wariantów
    present_v1 = (lambda items: [v for v in items if not v.get("file") or (files_root / v["file"]).exists()]) if files_root else (lambda items: items)
    present_v2 = (lambda items: without_missing_files(items, files_root)) if files_root else (lambda items: items)
    videos = present_v1(merge_by_key(old_v1, fresh_videos, "id", prune, v1_drop))
    cards = present_v2(merge_cards(old_v2, fresh_cards, prune, drop, drop_variants))
    # punkt odniesienia bezpiecznika: obecny spis po jawnych decyzjach (bez --prune i bez świeżych renderów)
    baseline_v1 = present_v1(merge_by_key(old_v1, [], "id", False, v1_drop))
    baseline_v2 = present_v2(merge_cards(old_v2, [], False, drop, drop_variants))
    try:
        check_shrink(manifest_v2.name, len(baseline_v2), len(cards), allow_shrink)
        check_shrink(manifest.name, len(baseline_v1), len(videos), allow_shrink)
    except ShrinkRefused as refusal:
        print(f"  ✋ {refusal}")
        print(f"     Z tego worktree: {len(fresh_cards)} kart. Pojedyncze filmy: python3 tools/studio_publish.py final/samples/<plik>.mp4")
        return 3
    now = datetime.datetime.now().isoformat(timespec="seconds")
    save_listing(manifest, keep_dated=len(videos) < len(old_v1), data={"version": VERSION, "project": PROJECT.name, "name": "Rolki i odcinki YouTube", "generatedAt": now,
                            "root": "..", "source": origin, "videos": videos})
    save_listing(manifest_v2, keep_dated=len(cards) < len(old_v2), data={"version": 2, "project": PROJECT.name, "name": "Rolki i odcinki YouTube", "generatedAt": now,
                               "root": "..", "source": origin, "cards": cards})
    groups = list(dict.fromkeys(v["group"] for v in videos))
    project = {"id": PROJECT.name, "name": "Rolki i odcinki YouTube",
               "description": "Klipy z sesji nagraniowych i starszych odcinków kanału: rolki, reklamy, zajawki, odcinki 16:9",
               "groups": groups, "formats": [k for k in KIND_ORDER if any(v["kind"] == k for v in videos)],
               # 21.11: panel (Studio main, karty) czyta manifest v2; v1 zostaje obok dla zgodności
               "manifest": str(manifest_v2.relative_to(index_file.parent)), "updated": now, "videos": len(videos),
               # 21.11: baza kwestii z dogrywek (export_lines.py) — strona /kwestie w Studiu
               "lines": str((manifest_v2.parent / "lines.json").relative_to(index_file.parent))}
    index["projects"] = [p for p in index["projects"] if p["id"] != project["id"]] + [project]
    index["generatedAt"] = now
    save_listing(index_file, index)
    print(f"{len(videos)} filmów w {len(groups)} seriach → {index_file} [{origin.get('branch')} {origin.get('commit')}]")
    print(f"v2: {len(cards)} kart (z tego worktree {len(fresh_cards)}{', --prune' if prune else ', scalone z obecnym spisem'}), "
          f"pominięte odrzucone/usunięte: {len(drop)} kart, {len(drop_variants)} wariantów")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Eksport filmów do Studia (scalenie z obecnym spisem).")
    ap.add_argument("--prune", action="store_true", help="spis tylko z tego worktree: karty spoza niego znikają")
    ap.add_argument("--allow-shrink", action="store_true", help="zgoda na spadek liczby kart o więcej niż 10%%")
    args = ap.parse_args([] if argv is None else argv)
    # 21.11: spis filmów z karty ocen — liczona na nowo przy każdym eksporcie (0,1 s), inaczej nowe/przemianowane
    # klipy nie trafiały do Studia (stara „kody-15-minut” zamiast „kody-od-generowania”)
    import contextlib, io, scorecard
    with contextlib.redirect_stdout(io.StringIO()):
        scorecard.main()
    rows = json.load(open(DATA / "scorecard.json"))["rows"]
    history = json.load(open(DATA / "video-history.json")) if (DATA / "video-history.json").exists() else {}
    THUMBS.mkdir(parents=True, exist_ok=True)
    ledger_file = OUT / "exports" / "versions.json"
    ledger = json.load(open(ledger_file)) if ledger_file.exists() else {}
    origin = git_origin()
    removed_file = OUT / "exports" / "removed.json"
    removed = set(json.load(open(removed_file))) if removed_file.exists() else set()   # usunięte w studio_cleanup.py
    published = 0
    videos = []
    for row in sorted(rows, key=lambda r: (r["seriesName"], KIND_ORDER.index(r["kind"]), r["id"])):
        # odcinek sklejony z przerywnikami o usługach (assemble_episode.py) ma pierwszeństwo przed gołym renderem
        with_inserts = row["file"].replace(".mp4", "--with-inserts.mp4")
        if row["kind"] == "odcinek" and (FINAL / "samples" / with_inserts).exists():
            row = dict(row, file=with_inserts)
        # 17.11 (Agata recenzowała shorty bez dogrywek): short z hakiem i zakończeniem z dogrywek
        # (assemble_short.py) jest wersją do publikacji — Studio pokazuje ją zamiast gołego renderu. Tylko shorty
        # z bieżącego planu: stare `--with-dubs` (np. kody-15-minut sprzed przemianowania) zostają na dysku
        with_dubs = row["file"].replace(".mp4", "--with-dubs.mp4")
        if row["id"] in SHORTS_WITH_DUBS and (FINAL / "samples" / with_dubs).exists():
            row = dict(row, file=with_dubs)
        if row["id"] in removed:
            continue
        # wstawki (ins-*) i gagi to klocki do sklejania odcinków/rolek, nie filmy do przeglądu (21.11: zaśmiecały Studio)
        if row["id"].startswith(("ins-", "gag-")):
            continue
        video = FINAL / "samples" / row["file"]
        if not video.exists():
            print(f"  brak pliku: {row['file']}")
            continue
        entry = publish(video, origin)
        if entry:
            published += 1
            ledger.setdefault(video.stem, []).insert(0, entry)
        thumbnail(SAMPLES / video.name, row, THUMBS / f"{row['id']}.jpg")
        videos.append(video_entry(row, history, ledger))
    fresh_cards, stats = build_v2(rows, history, ledger, origin, removed)
    # pliki są już we wspólnym folderze — historia wersji zapisuje się zawsze, także przy odmowie zapisu spisu
    write_json(ledger_file, ledger)
    rejected_cards, rejected_variants = studio_rejections()
    code = merge_and_save(videos, fresh_cards, origin, rejected_cards | removed, prune=args.prune, allow_shrink=args.allow_shrink,
                          drop_variants=rejected_variants | removed, files_root=OUT)
    if code:
        return code
    print(f"   {published} nowych wersji plików, {stats['files']} plików v2, {stats['built']} nowych podglądów")
    import export_lines
    try:
        export_lines.main()
    except FileNotFoundError as error:   # worktree bez raw/ (poza gitem) — spis już zapisany, baza kwestii zostaje stara
        print(f"  ⚠ baza kwestii bez zmian: {error.filename} nie istnieje w tym worktree")
    return 0




# ── v2: jedna karta na film, w niej warianty × formaty × wersje (21.11, MK: „karta danego odcinka,
#    a pod nią wszystkie wersje”; „szybciej, bez zacinania”) — podglądy robione PRZY EKSPORCIE ──────────
import re as _re
from concurrent.futures import ThreadPoolExecutor

MANIFEST_V2 = OUT / "exports" / "studio-manifest-v2.json"
PREVIEWS = OUT / "final" / "previews"
STUDIO_DECISIONS = Path(os.path.expanduser(os.environ.get("STUDIO_DECISIONS", "~/Repo/flowbiz-ads-studio-cmo/data/videos")))
# przemianowane klipy → karta, pod którą mają się pokazać (decyzje Mateusza wisiały na starych id)
CARD_ALIASES = {"ch-doram-6-kody-od-generowania": "ch-doram-6-kody-15-minut"}
FORMAT_LABEL = {"reels": "9:16 rolka", "feed": "4:5 feed", "ad": "9:16 reklama", "ad45": "4:5 reklama",
                "youtube": "16:9", "master1440": "16:9 · 1440p"}
MASTERS = {"ep-doram": "26-11-meble-zamowienia-z-excela", "ep-open-mercato-offers": "19-11-oferta-w-5-minut",
           "ep-rezon": "03-12-pamiatki-b2b", "ep-8-wdrozen": "10-12-8-wdrozen"}
MASTER_DIR = Path.home() / "tailnet-pliki" / "odcinki-2026-11-21"
# paleta: F (forest, Flowbiz) i S (AI Słupsk); A to stara paleta sprzed 13.10 — pomijana
FILE_RE = _re.compile(r"^(?P<variant>.+?)__(?P<fmt>[a-z0-9]+)-(?P<pal>[FS])(?P<pub>--with-dubs|--with-inserts)?\.mp4$")


def studio_rejections(project=None):
    """(karty odrzucone w Studiu w całości, warianty oznaczone „odrzucony”) — osobno, patrz merge_cards."""
    project = project or PROJECT.name
    cards, variants = set(), set()
    for f in STUDIO_DECISIONS.glob(f"video-mentions--{project}--*.json"):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        vid = f.stem.split(f"--{project}--", 1)[1]
        if d.get("section") == "odrzucone":
            cards.add(vid)
            if "--" in vid:   # plik decyzji samego wariantu (karta--wariant) — to odrzucenie wariantu, nie karty
                variants.add(vid)
        variants |= {variant for variant, mark in (d.get("variants") or {}).items() if (mark or {}).get("mark") == "odrzucony"}
    return cards, variants


def rejected_ids(project=None):
    """Id filmów/wariantów oznaczonych w Studiu jako „odrzucone” (montaż i eksport je pomijają)."""
    project = project or PROJECT.name
    out = set()
    for f in STUDIO_DECISIONS.glob(f"video-mentions--{project}--*.json"):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        vid = f.stem.split(f"--{project}--", 1)[1]
        if d.get("section") == "odrzucone":
            out.add(vid)
        for variant, mark in (d.get("variants") or {}).items():
            if (mark or {}).get("mark") == "odrzucony":
                out.add(variant)
    return out


def build_preview(src, dst):
    """Lekki podgląd do przeglądarki: krótszy bok 720 px, ~2 Mb/s, faststart — Studio go tylko podaje."""
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src),
                    "-vf", "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "28", "-maxrate", "2500k", "-bufsize", "5000k", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(tmp)], check=True)
    os.replace(tmp, dst)
    return True


def episode_marks(vid, src):
    """21.11: rozdziały i miejsca wstawek odcinka (z assemble_episode → assembly.json) — strona filmu w Studiu
    pokazuje je jako klikalne znaczniki, żeby Mateusz przeskakiwał od wstawki do wstawki."""
    if not src.stem.endswith("--with-inserts"):
        return {}
    report_file = PROJECT / "data" / "assembly.json"
    entry = (json.load(open(report_file)) if report_file.exists() else {}).get(vid) or {}
    marks = {}
    if entry.get("chapter_list"):
        marks["chapters"] = entry["chapter_list"]
    if entry.get("inserts"):
        marks["inserts"] = entry["inserts"]
    return marks


def build_v2(rows, history, ledger, origin, removed):
    """Karty v2 z renderów TEGO worktree (bez zapisu — scala i zapisuje main())."""
    rejected = rejected_ids() | removed
    by_variant = {}
    for f in sorted((FINAL / "samples").glob("*.mp4")):
        m = FILE_RE.match(f.name)
        if m:
            by_variant.setdefault(m["variant"], {}).setdefault(m["fmt"], []).append((bool(m["pub"]), f))
    cards, jobs = {}, []
    for row in sorted(rows, key=lambda r: (r["seriesName"], KIND_ORDER.index(r["kind"]), r["id"])):
        vid = row["id"]
        if vid.startswith(("ins-", "gag-")) or vid in rejected or vid not in by_variant:
            continue
        card_id = CARD_ALIASES.get(vid, vid.split("--")[0])
        card = cards.setdefault(card_id, {"id": card_id, "title": row["title"], "group": row["seriesName"],
                                          "kind": row["kind"], "brand": row["brand"], "variants": []})
        formats = []
        for fmt, files in sorted(by_variant[vid].items()):
            pub = [f for p, f in files if p]
            src = (pub or [f for p, f in files])[0]   # wersja do publikacji (z dogrywkami / wstawkami) ma pierwszeństwo
            entry = publish(src, origin)
            if entry:
                ledger.setdefault(src.stem, []).insert(0, entry)
            preview = PREVIEWS / f"{src.stem}.mp4"
            jobs.append((SAMPLES / src.name, preview))
            thumb = THUMBS / f"{src.stem}.jpg"
            thumbnail(SAMPLES / src.name, row, thumb)
            formats.append({"format": fmt, "label": FORMAT_LABEL.get(fmt, fmt), "file": f"final/samples/{src.name}",
                            "preview": f"final/previews/{src.stem}.mp4", "thumb": f"final/thumbs/{src.stem}.jpg",
                            "duration": row["duration"], "versions": ledger.get(src.stem, []),
                            **episode_marks(vid, src)})
        if vid in MASTERS and (MASTER_DIR / f"{MASTERS[vid]}-1440p.mp4").exists():
            master = MASTER_DIR / f"{MASTERS[vid]}-1440p.mp4"
            entry = publish(master, origin)
            if entry:
                ledger.setdefault(master.stem, []).insert(0, entry)
            formats.append({"format": "master1440", "label": FORMAT_LABEL["master1440"], "file": f"final/samples/{master.name}",
                            "preview": formats[0]["preview"] if formats else None, "duration": row["duration"],
                            "versions": ledger.get(master.stem, [])})
        label = "bazowy" if vid == card_id else vid.replace(card_id + "--", "").replace("-", " ")
        card["variants"].append({"id": vid, "label": label, "hook": row["hook_text"], "score": row["score"],
                                 "history": history.get(vid) or [], "formats": formats})
    with ThreadPoolExecutor(max_workers=4) as pool:
        built = sum(pool.map(lambda j: build_preview(*j), jobs))
    for card in cards.values():
        card["primary"] = primary_of(card)
    return list(cards.values()), {"files": len(jobs), "built": built}


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
