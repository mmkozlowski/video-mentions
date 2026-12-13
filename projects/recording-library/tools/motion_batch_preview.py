#!/usr/bin/env python3
"""Podgląd partii rolek z animacjami (od 13.12): przed/po każdej rolki + opcjonalna sekcja dźwięków do odsłuchu.

  python3 tools/motion_batch_preview.py partia.json ~/tailnet-pliki/rolki-animacje/partia-01/

partia.json: {"title": "...", "summary": "<html>", "reels": [{"variant": "o14-b1--anim", "title": "...", "date": "13.12",
              "changes": ["0:07 …", …], "gates": "B1 ok · B2 ok · B3 ok"}], "audio": [{"title", "note", "items": [[label, plik]]}],
              "demo": [{"title", "note", "file"}]}
Pliki wideo kopiowane obok podglądu: <variant>__przed.mp4 (gotowa rolka ze Studia) i <variant>__po.mp4.
"""
import html
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from motion_samples import FINALS  # noqa: E402
from sources import PROJECT  # noqa: E402


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2]).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    cards = []
    for r in spec["reels"]:
        variant = r["variant"]
        clip = variant.rsplit("--", 1)[0]
        shutil.copy(FINALS / f"{clip}__reels-F.mp4", out / f"{variant}__przed.mp4")
        shutil.copy(PROJECT / "final" / "samples" / f"{variant}__reels-F.mp4", out / f"{variant}__po.mp4")
        changes = "".join(f"<li>{html.escape(c)}</li>" for c in r["changes"])
        cards.append(f"""<section><h2><span class="st">{html.escape(r['date'])}</span>{html.escape(r['title'])}</h2>
<p class="lbl">{html.escape(variant)} · {html.escape(r.get('gates', ''))}</p>
<div class="pair"><figure><figcaption>Przed (Studio)</figcaption><video src="{variant}__przed.mp4" controls playsinline preload="metadata"></video></figure>
<figure><figcaption>Po: animacje + dźwięki</figcaption><video src="{variant}__po.mp4" controls playsinline preload="metadata"></video></figure></div>
<details open><summary>Co doszło</summary><ul>{changes}</ul></details></section>""")
    audio = []
    for block in spec.get("audio", []):
        items = []
        for label, path in block["items"]:
            src = Path(path) if Path(path).is_absolute() else PROJECT / path
            shutil.copy(src, out / src.name)
            items.append(f'<figure><figcaption>{html.escape(label)}</figcaption><audio src="{src.name}" controls preload="metadata"></audio></figure>')
        audio.append(f"""<section><h2><span class="st">♪</span>{html.escape(block['title'])}</h2><p>{block['note']}</p>
<div class="pair">{''.join(items)}</div></section>""")
    for demo in spec.get("demo", []):
        src = Path(demo["file"]).expanduser()
        shutil.copy(src, out / src.name)
        audio.append(f"""<section><h2><span class="st">▶</span>{html.escape(demo['title'])}</h2><p>{demo['note']}</p>
<div class="pair"><figure><video src="{src.name}" controls playsinline preload="metadata"></video></figure></div></section>""")
    (out / "podglad.html").write_text(f"""<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(spec['title'])}</title><style>
body{{background:#071B15;color:#fff;font-family:system-ui,sans-serif;padding:16px;max-width:1200px;margin:auto;line-height:1.45}}
h1{{font-size:24px}} h2{{font-size:20px;display:flex;gap:12px;align-items:center}} .st{{background:#2FD3A0;color:#0E1F1A;border-radius:8px;padding:2px 12px;white-space:nowrap}}
section{{border-top:1px solid #1F4A3E;padding:18px 0}} .lbl{{color:#A7B8B1;font-size:14px}} .pair{{display:flex;gap:16px;flex-wrap:wrap}}
figure{{margin:0;flex:1;min-width:240px}} figcaption{{color:#F4A72A;font-weight:700;margin-bottom:6px}} video{{width:100%;max-width:340px;border-radius:12px;background:#000}} audio{{width:100%}}
.sum{{background:#0E2A22;padding:12px 16px;border-radius:10px}} summary{{cursor:pointer;color:#A7B8B1}} li{{margin:3px 0}}</style></head><body>
<h1>{html.escape(spec['title'])}</h1><div class="sum">{spec['summary']}</div>
{''.join(audio)}{''.join(cards)}</body></html>""")
    print(out / "podglad.html")


if __name__ == "__main__":
    main()
