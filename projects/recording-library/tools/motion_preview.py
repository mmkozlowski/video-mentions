import json, sys, html
from pathlib import Path
specs_dir, out, title, order = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4].split(",")
titles = {"ch-vibe-6-puenta": "Bariera budowania spadła, projektowania nie", "r2711-a2": "Mój asystent AI to 3 klocki",
          "o14-b3": "Ile pól na start? (Open Mercato w produkcji)", "r2711-vc2": "Prototyp w 2 dni zamiast wymagań na miesiąc"}
cards, total = [], 0.5   # 0,5 kr = jingiel B
for name in order:
    s = json.loads((specs_dir / f"{name}.json").read_text())
    cost = s.get("higgsfield", {}).get("credits", 0); total += cost
    f = f"{s['clip']}--{s['style']}"
    vids = [("Przed", "przed"), ("Animacje", "po"), ("Animacje + dźwięki", "po-dzwiek")]
    if s["style"] == "J":
        vids = [("Przed", "przed"), ("Z jinglem A", "po-dzwiek")]
    figs = "".join(f'<figure><figcaption>{c}</figcaption><video src="{f}__{suf}.mp4" controls playsinline preload="metadata"></video></figure>' for c, suf in vids)
    cards.append(f"""<section><h2><span class="st">{s['style']}</span>{html.escape(titles.get(s['clip'], s['clip']))}</h2>
<p class="lbl">{html.escape(s['label'])} · fragment {s['fragment'][0]:.1f}–{s['fragment'][1]:.1f} s · Higgsfield: <b>{cost} kr</b></p>
<p>{html.escape(s['note'])}</p><div class="pair">{figs}</div></section>""")
jingle = """<section><h2><span class="st">♪</span>Jingiel — do wyboru</h2>
<p class="lbl">1–2 s, ten sam na końcu każdej rolki (wejście planszy końcowej). Oba bez ryzyka Content ID: A to nasz jingiel kanału z ElevenLabs, B wygenerowany teraz.</p>
<div class="pair"><figure><figcaption>A — skrót jingla kanału (jingle-2, ElevenLabs, 0 kr)</figcaption><audio src="jingiel-a.mp3" controls preload="metadata"></audio></figure>
<figure><figcaption>B — nowy „podpis dźwiękowy” (Higgsfield Mirelo SFX, 0,5 kr)</figcaption><audio src="jingiel-b.mp3" controls preload="metadata"></audio></figure></div>
<p>Jingiel A w użyciu: próbka J niżej.</p></section>"""
out.write_text(f"""<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>
body{{background:#071B15;color:#fff;font-family:system-ui,sans-serif;padding:24px;max-width:1200px;margin:auto}}
h1{{font-size:26px}} h2{{font-size:21px;display:flex;gap:12px;align-items:center}} .st{{background:#2FD3A0;color:#0E1F1A;border-radius:8px;padding:2px 12px}}
section{{border-top:1px solid #1F4A3E;padding:18px 0}} .lbl{{color:#A7B8B1}} .pair{{display:flex;gap:16px;flex-wrap:wrap}}
figure{{margin:0;flex:1;min-width:240px}} figcaption{{color:#F4A72A;font-weight:700;margin-bottom:6px}} video{{width:100%;max-width:340px;border-radius:12px;background:#000}} audio{{width:100%}}
.sum{{background:#0E2A22;padding:12px 16px;border-radius:10px;line-height:1.5}}</style></head><body>
<h1>{html.escape(title)}</h1><div class="sum">Łączny koszt Higgsfield: <b>{total:g} kredytów</b> z 50 (wstawka wideo 28 + jingiel B 0,5).<br>
Głos, twarz, napisy, plansze i muzyka (Way Back Home z Biblioteki audio YouTube) pochodzą z gotowych rolek ze Studia. Animacje i efekty leżą na wierzchu.<br>
<b>Dźwięki:</b> nasza biblioteka efektów <code>assets/sfx</code> (ElevenLabs, plan płatny, 0 kr), 12–22 dB pod głosem. Każdy efekt startuje w klatce, w której coś się pojawia (sprawdzone na klatkach i różnicy audio).
<b>Wzorzec:</b> reklama <code>ad-19-ra1</code> „Prezes na lotnisku” (21.11): z partii 21.11, w której efekty siedzą na wejściu każdej planszy: szum przy przebitce, powiadomienie przy czacie, pop przy logo i liście. Ten sam słownik przeniosłem na ikony i ekrany.<br>
To są próbki. Nic nie jest opublikowane ani wgrane do Studia.</div>
{jingle}{''.join(cards)}</body></html>""")
