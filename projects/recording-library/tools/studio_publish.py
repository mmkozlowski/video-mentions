#!/usr/bin/env python3
"""Nowa wersja wskazanych filmów w Studiu BEZ przebudowy spisu (scalenie, nie nadpisanie).

`export_studio.main()` od 10.12 scala renderów worktree z obecnym spisem (wcześniej budował go od zera i z niepełnego
worktree kasował karty innych sesji). Ten skrypt robi tylko to, co trzeba przy poprawce kilku filmów — z bramkami:

  1. bramki rolki (WYTYCZNE „Bramki rolki”): B1 edge_check z data/edge-check.json, B2 kontrola sensu qa/<id>.json
     (A–H, qa_review.py) i B3 niezależny przegląd qa/<id>.review.json (qa_independent.py) — obie nowsze niż plik;
     wyjątek tylko z ręcznie wpisanym powodem — inaczej plik nie wychodzi do Studia;
  2. kopia spisu i indeksu (.bak-<data>-studio-publish);
  3. export_studio.publish(): poprzednia wersja pliku → versions/<film>/<data>.mp4, nowa w final/samples;
  4. podgląd i miniatura od nowa;
  5. w studio-manifest-v2.json podmieniony TYLKO format tego wariantu (czas, wersje, ścieżki) i dopisana historia;
     `updated` w studio-index.json, żeby Studio przeładowało miniatury.

  python3 tools/package.py <klip> --render        # od 10.12 bez eksportu do Studia (domyślnie)
  python3 tools/studio_publish.py final/samples/o14-b3__reels-F.mp4 [kolejne…]

Tryb okładki (16.12, stała zgoda MK #7 — weryfikator okładek wrzuca okładki ✓ sam):
  python3 tools/studio_publish.py --cover okladka.jpg --card <id karty> [--variant V] [--format F]
Podmienia TYLKO `thumb` jednego formatu na `final/thumbs/<wariant>__cover.jpg`. Poprzednia okładka →
versions/<nazwa okładki>/<data>.jpg (zostają KEEP_VERSIONS najnowsze). Nie rusza wideo, podglądu, wersji filmu,
sekcji/statusu karty ani publishAt (te żyją w Studiu, nie w spisie). Ten sam obraz drugi raz = bez zmian.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import export_studio as ex
from media_retention import KEEP_VERSIONS, prune_versions
from sources import DATA, PROJECT

MANIFEST = ex.OUT / "exports" / "studio-manifest-v2.json"
LEDGER = ex.OUT / "exports" / "versions.json"
EDGE_REPORT = DATA / "edge-check.json"


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout
    return round(float(out), 1)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cover_target(variant, fmt_entry):
    """Okładka już podpięta zostaje pod swoją nazwą (eksport rozpoznaje ją po `__cover.jpg`); nowa — `<wariant>__cover.jpg`."""
    current = fmt_entry.get("thumb") or ""
    if current.endswith(ex.COVER_SUFFIX):
        return current
    return f"final/thumbs/{variant}{ex.COVER_SUFFIX}"


def publish_cover(cover, card_id, variant_id=None, fmt=None, manifest_path=None, index_path=None):
    """Wrzuca samą okładkę do karty. Zwraca słownik z wynikiem; SystemExit przy złym wejściu (nic nie zmienia)."""
    manifest_path = manifest_path or MANIFEST
    index_path = index_path or ex.INDEX
    cover = Path(cover).resolve()
    if not cover.is_file():
        raise SystemExit(f"✗ brak pliku okładki {cover} — nic nie wrzucam")
    if cover.suffix.lower() not in (".jpg", ".jpeg") or cover.read_bytes()[:3] != b"\xff\xd8\xff":
        raise SystemExit(f"✗ {cover.name}: okładka musi być plikiem JPEG (.jpg) — nic nie wrzucam")
    with ex.export_lock(manifest_path.parent):
        manifest = json.load(open(manifest_path))
        card = next((c for c in manifest["cards"] if c["id"] == ex.CARD_ALIASES.get(card_id, card_id)), None)
        if card is None:
            raise SystemExit(f"✗ {card_id}: brak karty w spisie Studia — nic nie wrzucam")
        primary = card.get("primary") or {}
        variant_id = variant_id or primary.get("variant")
        variant = next((v for v in card.get("variants", []) if v["id"] == variant_id), None)
        if variant is None:
            raise SystemExit(f"✗ {card_id}: brak wariantu {variant_id} — nic nie wrzucam")
        fmt = fmt or (primary.get("format") if variant_id == primary.get("variant") else None) \
            or (variant["formats"][0]["format"] if len(variant.get("formats", [])) == 1 else None)
        fmt_entry = next((x for x in variant.get("formats", []) if x["format"] == fmt), None)
        if fmt_entry is None:
            raise SystemExit(f"✗ {card_id}/{variant_id}: brak formatu {fmt} (podaj --format) — nic nie wrzucam")
        relative = cover_target(variant_id, fmt_entry)
        target = ex.OUT / relative
        new_sha = sha256(cover)
        result = {"card": card["id"], "variant": variant_id, "format": fmt, "thumb": relative, "sha256": new_sha,
                  "archived": None, "changed": False}
        if target.exists() and sha256(target) == new_sha and fmt_entry.get("thumb") == relative:
            return result
        if target.exists():
            stamp = datetime.datetime.fromtimestamp(target.stat().st_mtime).strftime("%Y%m%d-%H%M%S")
            archive = ex.VERSIONS / target.stem / f"{stamp}{target.suffix}"
            archive.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, archive)
            for old, _, _ in prune_versions(archive.parent, KEEP_VERSIONS):
                old.unlink()
            result["archived"] = str(archive)
        stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
        for f in (manifest_path, index_path):
            if f.exists():
                shutil.copy2(f, f.with_name(f"{f.name}.bak-{stamp}-studio-publish-cover"))
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
        shutil.copy2(cover, tmp)
        os.utime(tmp)   # A6 porównuje datę okładki z wersją rolki — liczy się chwila wrzutki, nie data pliku źródłowego
        os.replace(tmp, target)
        fmt_entry["thumb"] = relative
        now = datetime.datetime.now().isoformat(timespec="seconds")
        manifest["generatedAt"] = now
        ex.write_json(manifest_path, manifest)
        if index_path.exists():
            index = json.load(open(index_path))
            for project in index.get("projects", []):
                if project.get("id") == PROJECT.name:
                    project["updated"] = now   # Studio dokleja `updated` do thumbUrl — bez tego przeglądarka trzyma starą
            ex.write_json(index_path, index)
        result["changed"] = True
        return result


def main_cover(argv):
    parser = argparse.ArgumentParser(description="Wrzutka samej okładki do karty w Studiu.")
    parser.add_argument("--cover", required=True)
    parser.add_argument("--card", required=True)
    parser.add_argument("--variant")
    parser.add_argument("--format")
    args = parser.parse_args(argv)
    result = publish_cover(args.cover, args.card, args.variant, args.format)
    where = f"{result['card']} / {result['variant']} / {result['format']}"
    if not result["changed"]:
        print(f"= {where}: ta sama okładka już jest ({result['thumb']}) — bez zmian")
    else:
        print(f"✓ {where}: okładka → {result['thumb']}"
              f"{' (poprzednia w ' + result['archived'] + ')' if result['archived'] else ''}; sekcja i publishAt bez zmian")
    print(json.dumps(result, ensure_ascii=False))


def main():
    if "--cover" in sys.argv[1:]:
        return main_cover(sys.argv[1:])
    files = [Path(f).resolve() for f in sys.argv[1:]]
    if not files:
        raise SystemExit(__doc__)
    edges = json.load(open(EDGE_REPORT)) if EDGE_REPORT.exists() else {}
    # 08.12: najpierw walidacja WSZYSTKICH plików — przerwanie w połowie zostawiało skopiowane pliki bez wpisu w spisie
    for video in files:
        if not video.exists():
            raise SystemExit(f"✗ brak pliku {video} — nic nie publikuję")
        m = ex.FILE_RE.match(video.name)
        clip = m["variant"].split("--")[0] if m else None
        # 14.12: wariant <baza>--anim, gdzie baza sama jest wariantem (ad-33-g1--organiczna, …--pion, …--v2) — bramki
        # liczymy na bibliotece BAZY i zapisują się pod jej id; pierwszy człon nazwy prowadził do cudzej biblioteki
        base = m["variant"].removesuffix("--anim") if m else None
        if m and base != clip and (PROJECT / "qa" / f"{base}.json").exists():
            clip = base
        if not m or not (edges.get(clip) or {}).get("ok"):
            raise SystemExit(f"✗ {video.name}: zła nazwa albo brak zaliczonej kontroli krawędzi — nic nie publikuję")
        # 08.12 (MK: „rolki mają przestać trafiać do mnie z błędami”): kontrola sensu A–H gotowego pliku (B2)
        qa_file = PROJECT / "qa" / f"{clip}.json"
        qa = json.load(open(qa_file)) if qa_file.exists() else None
        if qa is None:
            raise SystemExit(f"✗ {clip}: brak qa/{clip}.json — najpierw python3 tools/qa_review.py {clip}; nic nie publikuję")
        if not qa.get("override"):
            if not qa.get("ok"):
                bad = ", ".join(k for k, v in qa["items"].items() if not v["ok"])
                raise SystemExit(f"✗ {clip}: kontrola sensu nie przeszła ({bad}) — popraw albo wyjątek z powodem: "
                                 f"qa_review.py {clip} --override \"powód\"; nic nie publikuję")
            checked = datetime.datetime.fromisoformat(qa["checked_at"]).timestamp()
            if checked < video.stat().st_mtime:
                raise SystemExit(f"✗ {clip}: qa/{clip}.json starszy niż plik — kontrola sensu od nowa; nic nie publikuję")
            # B3 (MK 09.12): niezależny przegląd świeżym kontekstem — bez niego rolka nie wychodzi (B4 = komplet B1–B3)
            b3_file = PROJECT / "qa" / f"{clip}.review.json"
            b3 = json.load(open(b3_file)) if b3_file.exists() else None
            if b3 is None:
                raise SystemExit(f"✗ {clip}: brak qa/{clip}.review.json — najpierw python3 tools/qa_independent.py {clip}; nic nie publikuję")
            if not b3.get("ok"):
                bad = ", ".join(k for k, v in b3["items"].items() if not v["ok"])
                raise SystemExit(f"✗ {clip}: niezależny przegląd (B3) oflagował {bad}: {b3.get('notatka_mk', '')} — popraw albo "
                                 f"wyjątek z powodem w qa_review.py {clip} --override \"powód\"; nic nie publikuję")
            if datetime.datetime.fromisoformat(b3["checked_at"]).timestamp() < video.stat().st_mtime:
                raise SystemExit(f"✗ {clip}: qa/{clip}.review.json starszy niż plik — B3 od nowa; nic nie publikuję")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
    for f in (MANIFEST, ex.INDEX):
        shutil.copy2(f, f.with_name(f"{f.name}.bak-{stamp}-studio-publish"))
    manifest = json.load(open(MANIFEST))
    ledger = json.load(open(LEDGER)) if LEDGER.exists() else {}
    history = json.load(open(DATA / "video-history.json")) if (DATA / "video-history.json").exists() else {}
    origin = ex.git_origin()
    cards = {c["id"]: c for c in manifest["cards"]}
    for video in files:
        m = ex.FILE_RE.match(video.name)
        if not m:
            raise SystemExit(f"{video.name}: nazwa nie pasuje do wzorca <wariant>__<format>-<paleta>.mp4")
        variant, fmt = m["variant"], m["fmt"]
        clip = variant.split("--")[0]
        base = variant.removesuffix("--anim")   # bramki wariantu liczone pod id bazy (patrz walidacja wyżej)
        edge = edges.get(base) if base != clip and (PROJECT / "qa" / f"{base}.json").exists() else edges.get(clip)
        if edge is None or not edge.get("ok"):
            raise SystemExit(f"✗ {clip}: brak zaliczonej kontroli krawędzi (python3 tools/edge_check.py {clip}) — nie publikuję")
        card = cards.get(ex.CARD_ALIASES.get(variant, clip))
        target_variant = next((v for v in (card or {}).get("variants", []) if v["id"] == variant), None)
        if target_variant is None:
            raise SystemExit(f"✗ {variant}: brak karty w spisie Studia — nowa karta wymaga pełnego eksportu (pamięć eksport-studia-z-sumy-wejsc)")
        entry = ex.publish(video, origin)
        if entry:
            ledger.setdefault(video.stem, []).insert(0, entry)
        sample = ex.SAMPLES / video.name
        preview = ex.PREVIEWS / f"{video.stem}.mp4"
        preview.unlink(missing_ok=True)
        ex.build_preview(sample, preview)
        thumb = ex.THUMBS / f"{video.stem}.jpg"
        thumb.unlink(missing_ok=True)
        ex.thumbnail(sample, {"duration": duration(sample)}, thumb)
        fmt_entry = next((x for x in target_variant["formats"] if x["format"] == fmt), None)
        if fmt_entry is None:
            fmt_entry = {"format": fmt, "label": ex.FORMAT_LABEL.get(fmt, fmt)}
            target_variant["formats"].append(fmt_entry)
        # 16.12: podpięta okładka (`__cover.jpg`) zostaje — jak w export_studio (a2d5983); A6 weryfikatora i tak
        # oflaguje okładkę starszą niż nowa wersja rolki
        cover = fmt_entry.get("thumb") or ""
        fmt_entry.update({"file": f"final/samples/{video.name}", "preview": f"final/previews/{video.stem}.mp4",
                          "thumb": cover if cover.endswith(ex.COVER_SUFFIX) else f"final/thumbs/{video.stem}.jpg",
                          "duration": duration(sample), "versions": ledger.get(video.stem, [])})
        # 09.12 odcinek jak ep-8-wdrozen: rozdziały i wstawki w spisie (Studio pokazuje podział); źródło: eksport odcinka
        ep_file = PROJECT / "build" / "library" / clip / "episode.json"
        if ep_file and ep_file.exists():
            ep = json.load(open(ep_file))
            if not ep.get("chapters") or not ep.get("inserts"):
                raise SystemExit(f"✗ {clip}: odcinek bez chapters/inserts w episode.json — nie publikuję")
            fmt_entry["chapters"], fmt_entry["inserts"] = ep["chapters"], ep["inserts"]
        target_variant["history"] = history.get(variant) or history.get(clip) or target_variant.get("history", [])
        print(f"✓ {variant} {fmt}: {fmt_entry['duration']} s, wersji {len(fmt_entry['versions'])}"
              f"{' (poprzednia w versions/)' if entry else ' (bez zmian pliku)'}")
    now = datetime.datetime.now().isoformat(timespec="seconds")
    manifest["generatedAt"] = now
    ex.write_json(MANIFEST, manifest)
    ex.write_json(LEDGER, ledger)
    index = json.load(open(ex.INDEX))
    for project in index.get("projects", []):
        if project.get("id") == PROJECT.name:
            project["updated"] = now
    ex.write_json(ex.INDEX, index)
    print(f"spis: {len(manifest['cards'])} kart (bez zmian liczby), {MANIFEST}")


if __name__ == "__main__":
    main()
