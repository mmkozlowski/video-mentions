#!/usr/bin/env python3
"""Podgląd miniatur dla Mateusza: podglad.html tylko z wariantów, które przeszły bramkę M (thumb_check.py → PASS).

  python3 tools/thumb_preview.py <katalog z miniaturami> [--title "ep-bom — miniatury"]

Bierze każdy obraz (.jpg/.jpeg/.png) z katalogu. Do podglądu trafia tylko taki, który ma obok <nazwa>.check.json
z result = PASS dla tego samego obrazu (odcisk sha256; starsze raporty: czas pliku). Pozostałe są wymienione z nazwy i powodu, bez obrazka:
wariant bez kompletu nie trafia do podglądu (bramka M, monti.md). Kod wyjścia 1, gdy żaden wariant nie przeszedł.
"""
import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def gate_status(image):
    """(True, metryki) dla PASS nowszego niż obraz; inaczej (False, powód)."""
    check = image.with_suffix(".check.json")
    if not check.exists():
        return False, "brak thumb_check (.check.json)"
    try:
        report = json.loads(check.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, "uszkodzony .check.json"
    if report.get("result") != "PASS":
        return False, "; ".join(report.get("failed") or ["FAIL"])
    # Odcisk obrazu w raporcie (thumb_check v2) rozstrzyga; czas pliku tylko dla starszych raportów — po git clone/pull
    # kolejność czasów jest przypadkowa.
    expected = report.get("image_sha256")
    if expected:
        if hashlib.sha256(image.read_bytes()).hexdigest() != expected:
            return False, "obraz zmieniony po sprawdzeniu — thumb_check od nowa"
    elif check.stat().st_mtime < image.stat().st_mtime:
        return False, "obraz zmieniony po sprawdzeniu — thumb_check od nowa"
    return True, report.get("metrics", {})


def build(folder, title):
    images = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGE_SUFFIXES and not p.name.startswith("debug-"))
    passed, skipped = [], []
    for image in images:
        ok, info = gate_status(image)
        (passed if ok else skipped).append((image, info))
    cards = "\n".join(
        f'<figure><a href="{html.escape(image.name)}"><img src="{html.escape(image.name)}" alt="" loading="lazy"></a>'
        f'<figcaption><b>{html.escape(image.stem)}</b><span>oczy {m.get("eyes_pct", "–")}% · twarz {m.get("face_width_pct", "–")}%'
        f' · postać {m.get("figure_height_pct", "–")}% · M1 M2 M3 M5 ✓</span></figcaption></figure>'
        for image, m in passed)
    skipped_list = "".join(f"<li><code>{html.escape(image.name)}</code> — {html.escape(str(reason))}</li>" for image, reason in skipped)
    page = f"""<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>body{{margin:0;padding:16px;font:14px/1.4 system-ui,sans-serif;background:#0a0a0a;color:#fafafa}}
main{{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(360px,1fr))}}figure{{margin:0}}
img{{width:100%;border-radius:8px;display:block}}figcaption{{display:flex;flex-direction:column;gap:2px;padding:6px 2px}}
figcaption span,.note{{color:#a3a3a3;font-size:13px}}</style>
<h1>{html.escape(title)}</h1>
<p class="note">Tylko warianty z PASS bramki M (thumb_check.py). M4 (hasło, odznaki) i M6 (dane klientów) sprawdzone okiem przed oddaniem.</p>
<main>{cards or '<p>Żaden wariant nie przeszedł bramki.</p>'}</main>
{f'<h2>Pominięte ({len(skipped)})</h2><ul class="note">{skipped_list}</ul>' if skipped else ''}
</html>
"""
    target = Path(folder) / "podglad.html"
    target.write_text(page, encoding="utf-8")
    return target, passed, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--title", default="Miniatury — do wyboru")
    args = parser.parse_args(argv)
    if not Path(args.folder).is_dir():
        print(f"✗ brak katalogu {args.folder}", file=sys.stderr)
        return 2
    target, passed, skipped = build(args.folder, args.title)
    print(f"{target}: {len(passed)} wariantów z PASS, pominięte {len(skipped)}")
    for image, reason in skipped:
        print(f"  ✗ {image.name}: {reason}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
