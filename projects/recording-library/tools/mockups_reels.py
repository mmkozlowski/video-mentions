"""Ekrany na cały pion do rolek — treść ze storyboardu, nie z jednego case'u (MK 01.12: „wrzucaj więcej
ekranów na całą stronę… pokaż też Telegram… żeby to było dynamiczne, a nie tylko moja twarz”).

Każda makieta bierze teksty z pola zdarzenia, a momenty z kotwic słownych (`at` w elementach), więc
pasuje do dowolnej rolki. Rejestrowane w MOCKUPS z mockups.py:

  task_pile   lista zadań, która rośnie i przytłacza (licznik, „po terminie”, pytanie na koniec)
  steps       schodki zapalane po kolei (prompt → kontekst → skill → agent)
  ai_chat     okno czatu AI: pytania i odpowiedzi po kolei (np. AI przepytuje o firmę)
  dictation   najpierw krótki wpis z klawiatury, potem dyktowanie z falą mikrofonu i długim tekstem
  om_field    Open Mercato: nowe pole własne w formularzu → pole w ofercie
  pile_grid   siatka kopii tego samego rekordu z licznikiem (np. 100 kopii poduszki)
  master_prompt  okno czatu z wklejonym DŁUGIM promptem: przewija się, sekcje się podświetlają,
                 wysłanie → pierwsze pytanie AI (MK 01.12: „bardziej ten master prompt niż jedno pytanie”)
  site_scroll  strona narzędzia w oknie przeglądarki (zrzut z packaging/brand/site-screens), przewija się,
               logo w pasku — gdy mówię nazwę narzędzia (MK 01.12: „Wispr Flow — ekran z ich strony, logo”)
  timeline    linia z przystankami, kamera przesuwa się po niej do kolejnego punktu, gdy go mówię
              (MK 01.12: „role, procesy… ekran, że się przesuwa po ekranie, a'la linia”)

Telegram z własną rozmową: `mockup` `telegram` z polem `messages` (patrz mockups.telegram_phone).
"""
import html
import json

from mockups import MOCKUPS, own_slate


def esc(text):
    return html.escape(str(text), quote=True)


def anchor(comp, value, start, default):
    """Kotwica elementu: brak → default, „+1.2” → od startu planszy, słowo/liczba → oś klipu."""
    if value is None:
        return default
    if isinstance(value, str) and value.startswith("+"):
        return start + float(value[1:])
    try:
        return max(start, comp.clock.at(value, floor=start - 0.05))
    except SystemExit:
        return default


FONT = '-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Inter,sans-serif'

# ── lista zadań ─────────────────────────────────────────────────────────────
TP_CSS = """
.slate.tpx .slate-body{align-items:center}
.tpx-win{position:relative;width:860px;height:1180px;border-radius:40px;background:#fff;overflow:hidden;text-align:left;font-family:%s;color:#14201b;
  box-shadow:0 40px 100px rgba(0,0,0,.55)}
.tpx-head{display:flex;align-items:center;justify-content:space-between;padding:34px 40px 22px;border-bottom:1px solid #E4E8E6}
.tpx-head b{font-size:46px;font-weight:800}
.tpx-cnt{min-width:150px;height:72px;border-radius:36px;background:#FDE7E5;color:#B42318;font-size:40px;font-weight:800;display:flex;align-items:center;justify-content:center;padding:0 26px}
.tpx-list{position:absolute;left:0;right:0;top:132px;bottom:0;overflow:hidden}
.tpx-track{padding:10px 30px}
.tpx-row{display:flex;align-items:center;gap:22px;padding:20px 12px;border-bottom:1px solid #EEF1EF;font-size:34px;opacity:0}
.tpx-row i{flex:none;width:40px;height:40px;border-radius:12px;border:3px solid #C3CCC8}
.tpx-row span{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tpx-row em{flex:none;font-style:normal;font-size:24px;font-weight:800;color:#B42318;background:#FDE7E5;border-radius:12px;padding:6px 14px}
.tpx-fade{position:absolute;left:0;right:0;bottom:0;height:220px;background:linear-gradient(rgba(255,255,255,0),#fff)}
.tpx-punch{position:absolute;left:50%%;top:50%%;transform:translate(-50%%,-50%%);width:760px;padding:44px 40px;border-radius:32px;background:#0E1F1A;color:#fff;
  font-size:58px;font-weight:800;line-height:1.1;text-align:center;opacity:0;box-shadow:0 30px 80px rgba(0,0,0,.45)}
.tpx-punch b{color:#2FD3A0}
""" % FONT


def task_pile(comp, ev, start, end):
    tasks = ev["tasks"]
    overdue = set(ev.get("overdue", []))
    rows = "".join(f'<div class="tpx-row" data-i="{i}"><i></i><span>{esc(t)}</span>{"<em>po terminie</em>" if i in overdue else ""}</div>'
                   for i, t in enumerate(tasks))
    punch = f'<div class="tpx-punch">{ev["punch"]}</div>' if ev.get("punch") else ""
    inner = (f'<div class="tpx-win"><div class="tpx-head"><b>{esc(ev.get("title", "Dziś"))}</b><span class="tpx-cnt">0</span></div>'
             f'<div class="tpx-list"><div class="tpx-track">{rows}</div><div class="tpx-fade"></div></div>{punch}</div>')
    sid = own_slate(comp, start, end, "tpx", TP_CSS, inner, pip=False)
    q, S, span = comp.q, f"#{sid}", end - start
    punch_at = anchor(comp, ev.get("punch_at"), start, start + span * 0.7) if punch else end
    fill = max(1.0, punch_at - start - 0.5)
    n = len(tasks)
    total = ev.get("total", n)
    # coraz szybciej: odstęp maleje jak przy zasypywaniu
    times = [start + 0.3 + fill * (k / n) ** 1.6 for k in range(n)]
    for k, t in enumerate(times):
        comp.js.append(f'tl.fromTo("{S} .tpx-row[data-i=\'{k}\']",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.22,ease:"power2.out"}},{q(t)});')
    visible = 12
    if n > visible:
        comp.js.append(f'tl.to("{S} .tpx-track",{{y:-{(n - visible) * 83},duration:{q(times[-1] - times[visible])},ease:"power1.in"}},{q(times[visible])});')
    comp.js.append(f'(function(){{var o={{v:0}},e=document.querySelector("{S} .tpx-cnt");tl.to(o,{{v:{total},duration:{q(fill)},ease:"power2.in",'
                   f'onUpdate:function(){{if(e)e.textContent=Math.round(o.v)}}}},{q(start + 0.3)});}})();')
    comp.js.append(f'tl.fromTo("{S} .tpx-cnt",{{scale:1}},{{scale:1.18,duration:0.15,yoyo:true,repeat:3}},{q(start + 0.3 + fill - 0.4)});')
    if punch:
        comp.js.append(f'tl.to("{S} .tpx-list",{{filter:"blur(6px)",opacity:0.5,duration:0.3}},{q(punch_at)});')
        comp.js.append(f'tl.fromTo("{S} .tpx-punch",{{opacity:0,scale:0.85}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(1.8)"}},{q(punch_at)});')


# ── schodki ─────────────────────────────────────────────────────────────────
ST_CSS = """
.slate.stx .slate-body{align-items:center}
.stx-stage{position:relative;width:880px;height:1040px;font-family:%s;text-align:left}
.stx-step{position:absolute;bottom:0;width:205px;border-radius:26px 26px 0 0;background:#13342B;border:3px solid #1F4A3E;border-bottom:0;opacity:.35;
  display:flex;flex-direction:column;justify-content:flex-start;align-items:center;padding-top:26px;gap:14px}
.stx-step .n{width:64px;height:64px;border-radius:50%%;background:#0E2A22;border:3px solid #2FD3A0;color:#2FD3A0;font-size:32px;font-weight:800;display:flex;align-items:center;justify-content:center}
.stx-step.on{opacity:1;background:#174438;border-color:#2FD3A0;box-shadow:0 0 50px rgba(47,211,160,.35)}
.stx-step.on .n{background:#2FD3A0;color:#0E1F1A}
.stx-lab{position:absolute;width:300px;text-align:center;opacity:0}
.stx-lab b{display:block;font-size:46px;font-weight:800;color:#fff}
.stx-lab span{display:block;font-size:28px;color:#A7B8B1;margin-top:6px;line-height:1.2}
""" % FONT


def steps(comp, ev, start, end):
    items = ev["steps"]
    k = len(items)
    w, gap = 205, 20
    html_steps, labs = [], []
    for i, it in enumerate(items):
        h = 230 + i * 170
        left = i * (w + gap)
        html_steps.append(f'<div class="stx-step" data-i="{i}" style="left:{left}px;height:{h}px"><span class="n">{i + 1}</span></div>')
        labs.append(f'<div class="stx-lab" data-i="{i}" style="left:{left + w / 2 - 150}px;bottom:{h + 24}px"><b>{esc(it["label"])}</b>'
                    f'<span>{esc(it.get("desc", ""))}</span></div>')
    inner = f'<div class="stx-stage">{"".join(html_steps)}{"".join(labs)}</div>'
    sid = own_slate(comp, start, end, "stx", ST_CSS, inner, pip=False)
    q, S = comp.q, f"#{sid}"
    for i, it in enumerate(items):
        t = anchor(comp, it.get("at"), start, start + 0.4 + i * (end - start - 0.8) / k)
        comp.js.append(f'tl.fromTo("{S} .stx-step[data-i=\'{i}\']",{{y:60}},{{y:0,duration:0.35,ease:"back.out(1.6)"}},{q(t)});')
        comp.js.append(f'tl.set("{S} .stx-step[data-i=\'{i}\']",{{opacity:1,backgroundColor:"#174438",borderColor:"#2FD3A0",boxShadow:"0 0 50px rgba(47,211,160,.35)"}},{q(t)});')
        comp.js.append(f'tl.set("{S} .stx-step[data-i=\'{i}\'] .n",{{backgroundColor:"#2FD3A0",color:"#0E1F1A"}},{q(t)});')
        comp.js.append(f'tl.fromTo("{S} .stx-lab[data-i=\'{i}\']",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35}},{q(t + 0.1)});')


# ── czat AI ─────────────────────────────────────────────────────────────────
AC_CSS = """
.slate.acx .slate-body{align-items:center}
.acx-win{width:880px;height:1200px;border-radius:36px;background:#212121;overflow:hidden;text-align:left;font-family:%s;color:#ECECEC;
  box-shadow:0 40px 100px rgba(0,0,0,.6);display:flex;flex-direction:column}
.acx-top{flex:none;display:flex;align-items:center;gap:16px;padding:28px 34px;border-bottom:1px solid #333;font-size:32px;font-weight:700}
.acx-top i{width:44px;height:44px;border-radius:50%%;background:#2FD3A0;display:inline-block}
.acx-feed{flex:1;display:flex;flex-direction:column;justify-content:flex-end;gap:26px;padding:30px 34px;overflow:hidden}
.acx-m{display:none;font-size:34px;line-height:1.35}
.acx-m.me{align-self:flex-end;max-width:80%%;background:#303030;border-radius:30px;padding:20px 28px}
.acx-m.ai{align-self:flex-start;max-width:92%%}
.acx-m.ai b{color:#2FD3A0}
.acx-dots{display:none;gap:10px;padding:10px 0} .acx-dots i{width:16px;height:16px;border-radius:50%%;background:#8E8E8E}
.acx-in{flex:none;margin:0 30px 30px;height:90px;border-radius:45px;background:#303030;color:#8E8E8E;font-size:30px;display:flex;align-items:center;padding:0 34px}
""" % FONT


def ai_chat(comp, ev, start, end):
    msgs = ev["messages"]
    feed = "".join(f'<div class="acx-m {m["who"]}" data-i="{i}">{m["text"]}</div>' for i, m in enumerate(msgs))
    inner = (f'<div class="acx-win"><div class="acx-top"><i></i>{esc(ev.get("app", "Czat AI"))}</div>'
             f'<div class="acx-feed">{feed}<div class="acx-dots"><i></i><i></i><i></i></div></div>'
             f'<div class="acx-in">{esc(ev.get("input", "Zapytaj o cokolwiek"))}</div></div>')
    sid = own_slate(comp, start, end, "acx", AC_CSS, inner, pip=False)
    q, S = comp.q, f"#{sid}"
    step = (end - start - 0.6) / max(1, len(msgs))
    for i, m in enumerate(msgs):
        t = anchor(comp, m.get("at"), start, start + 0.4 + i * step)
        if m["who"] == "ai":
            comp.js.append(f'tl.set("{S} .acx-dots",{{display:"flex"}},{q(max(start + 0.2, t - 0.45))});')
            comp.js.append(f'tl.set("{S} .acx-dots",{{display:"none"}},{q(t)});')
        comp.js.append(f'tl.set("{S} .acx-m[data-i=\'{i}\']",{{display:"block"}},{q(t)});')
        comp.js.append(f'tl.fromTo("{S} .acx-m[data-i=\'{i}\']",{{opacity:0,y:24}},{{opacity:1,y:0,duration:0.3,ease:"power2.out"}},{q(t)});')


# ── dyktowanie ──────────────────────────────────────────────────────────────
DC_CSS = """
.slate.dcx .slate-body{align-items:center}
.dcx-win{position:relative;width:880px;height:1120px;border-radius:36px;background:#fff;overflow:hidden;text-align:left;font-family:%s;color:#14201b;
  box-shadow:0 40px 100px rgba(0,0,0,.6)}
.dcx-bar{height:70px;background:#EEF1EF;display:flex;align-items:center;gap:12px;padding:0 28px;font-size:26px;color:#5E6E68}
.dcx-bar i{width:16px;height:16px;border-radius:50%%;background:#D0D6D2}
.dcx-box{margin:34px;min-height:300px;border:2px solid #D3DED9;border-radius:24px;padding:28px 30px;font-size:38px;line-height:1.35}
.dcx-short .c{display:inline-block;width:3px;height:40px;background:#14201b;vertical-align:middle;margin-left:4px}
.dcx-enter{display:inline-block;margin-left:16px;padding:4px 16px;border-radius:10px;border:2px solid #C3CCC8;font-size:26px;color:#5E6E68;opacity:0}
.dcx-long{display:none}
.dcx-long .w{opacity:0}
.dcx-mic{position:absolute;left:50%%;bottom:60px;transform:translateX(-50%%);display:flex;align-items:center;gap:22px;padding:22px 34px;border-radius:60px;background:#0E1F1A;color:#fff;font-size:30px;font-weight:700;opacity:0}
.dcx-mic .dot{width:22px;height:22px;border-radius:50%%;background:#E5484D}
.dcx-wave{display:flex;align-items:center;gap:6px;height:60px} .dcx-wave i{width:7px;border-radius:4px;background:#2FD3A0;height:20px}
.dcx-tag{position:absolute;right:34px;top:100px;padding:10px 20px;border-radius:16px;background:#FDE7E5;color:#B42318;font-size:26px;font-weight:800;opacity:0}
.dcx-tag.ok{background:#DDF5EA;color:#0F7D60}
/* wariant ChatGPT (MK 01.12: „interfejs bliższy GPT”): ciemne okno, logo, pole „Zapytaj o cokolwiek” na dole */
.dcx-win.gpt{background:#212121;color:#ECECEC}
.dcx-win.gpt .dcx-bar{background:#212121;border-bottom:1px solid #333;color:#ECECEC;font-weight:700;font-size:30px;height:96px}
.dcx-win.gpt .dcx-bar i{display:none} .dcx-win.gpt .dcx-bar .logo{font-size:42px}
.dcx-win.gpt .dcx-hello{position:absolute;left:0;right:0;top:300px;text-align:center;font-size:52px;font-weight:600;color:#ECECEC}
.dcx-win.gpt .dcx-box{position:absolute;left:30px;right:30px;bottom:200px;margin:0;min-height:0;max-height:640px;overflow:hidden;background:#303030;border:none;border-radius:36px;color:#ECECEC;font-size:36px}
.dcx-win.gpt .dcx-short .c{background:#ECECEC}
.dcx-win.gpt .dcx-enter{border-color:#555;color:#aaa}
.dcx-win.gpt .dcx-mic{bottom:70px;background:#ECECEC;color:#212121}
.dcx-win.gpt .dcx-tag{top:120px}
""" % FONT


def dictation(comp, ev, start, end):
    short = esc(ev.get("short", "napisz ofertę"))
    words = ev["long"].split()
    long_html = " ".join(f'<span class="w">{esc(w)}</span>' for w in words)
    bars = "".join("<i></i>" for _ in range(14))
    from package import logo
    gpt = ev.get("app") == "ChatGPT"
    bar = (f'<div class="dcx-bar">{logo("openai", 42)}<span>ChatGPT</span></div><div class="dcx-hello">W czym mogę pomóc?</div>' if gpt
           else f'<div class="dcx-bar"><i></i><i></i><i></i><span>{esc(ev.get("app", "Czat AI"))}</span></div>')
    inner = (f'<div class="dcx-win{" gpt" if gpt else ""}">{bar}'
             f'<span class="dcx-tag">{esc(ev.get("short_tag", "4 słowa"))}</span><span class="dcx-tag ok">{esc(ev.get("long_tag", f"{len(words)} słów"))}</span>'
             f'<div class="dcx-box"><div class="dcx-short"><span class="t"></span><span class="c"></span><span class="dcx-enter">Enter ↵</span></div>'
             f'<div class="dcx-long">{long_html}</div></div>'
             f'<div class="dcx-mic"><span class="dot"></span><span class="dcx-wave">{bars}</span><span>{esc(ev.get("mic", "dyktowanie"))}</span></div></div>')
    sid = own_slate(comp, start, end, "dcx", DC_CSS, inner, pip=False)
    q, S, span = comp.q, f"#{sid}", end - start
    switch = anchor(comp, ev.get("switch_at"), start, start + span * 0.4)
    raw = ev.get("short", "napisz ofertę")
    type_end = min(switch - 0.6, start + 0.4 + 0.07 * len(raw))
    comp.js.append(f'(function(){{var s={json.dumps(raw)},o={{n:0}},e=document.querySelector("{S} .dcx-short .t");'
                   f'tl.to(o,{{n:s.length,duration:{q(max(0.3, type_end - start - 0.4))},ease:"none",onUpdate:function(){{if(e)e.textContent=s.slice(0,Math.round(o.n))}}}},{q(start + 0.4)});}})();')
    comp.js.append(f'tl.fromTo("{S} .dcx-enter",{{opacity:0,scale:0.8}},{{opacity:1,scale:1,duration:0.2}},{q(type_end)});')
    comp.js.append(f'tl.fromTo("{S} .dcx-tag:not(.ok)",{{opacity:0}},{{opacity:1,duration:0.25}},{q(type_end + 0.2)});')
    comp.js.append(f'tl.set("{S} .dcx-short, {S} .dcx-tag:not(.ok)",{{display:"none"}},{q(switch)});')
    comp.js.append(f'tl.set("{S} .dcx-long",{{display:"block"}},{q(switch)});')
    comp.js.append(f'tl.fromTo("{S} .dcx-mic",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.3}},{q(switch)});')
    flow = max(0.8, end - switch - 1.2)
    comp.js.append(f'tl.to("{S} .dcx-long .w",{{opacity:1,duration:0.12,stagger:{round(flow / len(words), 3)}}},{q(switch + 0.2)});')
    for i in range(14):
        comp.js.append(f'tl.to("{S} .dcx-wave i:nth-child({i + 1})",{{height:{20 + (i * 37) % 40},duration:0.18,yoyo:true,repeat:{int(flow / 0.36)},ease:"sine.inOut"}},{q(switch + 0.05 * (i % 4))});')
    comp.js.append(f'tl.fromTo("{S} .dcx-tag.ok",{{opacity:0,scale:0.8}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2)"}},{q(switch + flow * 0.7)});')


# ── Open Mercato: pole własne ───────────────────────────────────────────────
OF_CSS = """
.slate.ofx .slate-body{align-items:center}
.ofx-win{position:relative;width:900px;height:1180px;border-radius:30px;background:#fff;overflow:hidden;text-align:left;font-family:%s;color:#0E1F1A;
  box-shadow:0 40px 100px rgba(0,0,0,.55)}
.ofx-top{height:84px;display:flex;align-items:center;gap:14px;padding:0 30px;border-bottom:1px solid #E4E8E6;font-size:28px;font-weight:800}
.ofx-top i{width:40px;height:40px;border-radius:11px;background:#0E1F1A}
.ofx-crumb{padding:24px 34px 6px;font-size:24px;color:#8A9893}
.ofx-h{padding:0 34px 20px;font-size:44px;font-weight:800}
.ofx-pane{position:absolute;left:0;right:0;top:200px;bottom:0;padding:0 34px}
.ofx-f{margin-bottom:26px} .ofx-f label{display:block;font-size:24px;font-weight:700;color:#5E6E68;margin-bottom:10px}
.ofx-in{height:78px;border:2px solid #DCE2DF;border-radius:16px;font-size:32px;line-height:74px;padding:0 22px}
.ofx-in.on{border-color:#1C9E7A;box-shadow:0 0 0 5px rgba(28,158,122,.15)}
.ofx-btn{display:inline-block;margin-top:14px;padding:22px 40px;border-radius:16px;background:#1C9E7A;color:#fff;font-size:30px;font-weight:800}
.ofx-offer{opacity:0}
.ofx-row{display:flex;justify-content:space-between;padding:24px 6px;border-bottom:1px solid #EEF1EF;font-size:31px}
.ofx-row span{color:#5E6E68} .ofx-row b{font-weight:700}
.ofx-row.new{background:#F2FBF7;box-shadow:inset 5px 0 0 #1C9E7A;padding-left:20px;opacity:0}
.ofx-chips{display:flex;gap:12px;margin-top:30px;opacity:0}
.ofx-chips span{padding:12px 20px;border-radius:22px;background:#E6F4EF;color:#0F7D60;font-size:24px;font-weight:700}
.ofx-cur{position:absolute;width:44px;height:44px;opacity:0;z-index:5}
""" % FONT

CURSOR = ('<svg class="ofx-cur" viewBox="0 0 24 24"><path fill="#0E1F1A" stroke="#fff" stroke-width="1.2" '
          'd="M5 3l14 8-6 1.5L10 19z"/></svg>')


def om_field(comp, ev, start, end):
    from package import logo
    name, kind, value = ev.get("field", "Termin próbki"), ev.get("kind", "Data"), ev.get("value", "12.12.2026")
    rows = "".join(f'<div class="ofx-row"><span>{esc(a)}</span><b>{esc(b)}</b></div>' for a, b in ev.get("offer_rows", [
        ("Klient", "Firma ABC"), ("Wartość", "18 400 zł"), ("Status", "Wysłana")]))
    inner = (f'<div class="ofx-win"><div class="ofx-top">{logo("openmercato", 40, "#0E1F1A")}</div>'
             f'<div class="ofx-pane ofx-form"><div class="ofx-crumb">Ustawienia › Pola własne › Oferta</div><div class="ofx-h">Nowe pole</div>'
             f'<div class="ofx-f"><label>Nazwa</label><div class="ofx-in ofx-name"><span class="t"></span></div></div>'
             f'<div class="ofx-f"><label>Typ</label><div class="ofx-in ofx-kind"><span class="a">Tekst</span><span class="b" style="display:none">{esc(kind)} ▾</span></div></div>'
             f'<div class="ofx-btn">Zapisz</div></div>'
             f'<div class="ofx-pane ofx-offer"><div class="ofx-crumb">Sprzedaż › Oferty › OF/2026/112</div><div class="ofx-h">Oferta OF/2026/112</div>'
             f'{rows}<div class="ofx-row new"><span>{esc(name)}</span><b>{esc(value)}</b></div>'
             f'<div class="ofx-chips"><span>Filtr: {esc(name)}</span><span>Eksport CSV</span></div></div>{CURSOR}</div>')
    sid = own_slate(comp, start, end, "ofx", OF_CSS, inner, pip=False)
    q, S, span = comp.q, f"#{sid}", end - start
    name_at = anchor(comp, ev.get("name_at"), start, start + 0.6)
    kind_at = anchor(comp, ev.get("kind_at"), start, name_at + 1.6)
    save_at = anchor(comp, ev.get("save_at"), start, kind_at + 1.2)
    offer_at = anchor(comp, ev.get("offer_at"), start, save_at + 0.8)
    chips_at = anchor(comp, ev.get("chips_at"), start, offer_at + 1.2)
    comp.js.append(f'tl.set("{S} .ofx-name",{{borderColor:"#1C9E7A",boxShadow:"0 0 0 5px rgba(28,158,122,.15)"}},{q(name_at)});')
    comp.js.append(f'(function(){{var s={json.dumps(name)},o={{n:0}},e=document.querySelector("{S} .ofx-name .t");'
                   f'tl.to(o,{{n:s.length,duration:0.9,ease:"none",onUpdate:function(){{if(e)e.textContent=s.slice(0,Math.round(o.n))}}}},{q(name_at)});}})();')
    comp.js.append(f'tl.set("{S} .ofx-cur",{{opacity:1,x:600,y:640}},{q(kind_at - 0.4)});')
    comp.js.append(f'tl.to("{S} .ofx-cur",{{x:380,y:520,duration:0.35}},{q(kind_at - 0.4)});')
    comp.js.append(f'tl.set("{S} .ofx-kind .a",{{display:"none"}},{q(kind_at)});')
    comp.js.append(f'tl.set("{S} .ofx-kind .b",{{display:"inline"}},{q(kind_at)});')
    comp.js.append(f'tl.set("{S} .ofx-name",{{borderColor:"#DCE2DF",boxShadow:"none"}},{q(kind_at)});')
    comp.js.append(f'tl.set("{S} .ofx-kind",{{borderColor:"#1C9E7A",boxShadow:"0 0 0 5px rgba(28,158,122,.15)"}},{q(kind_at)});')
    comp.js.append(f'tl.to("{S} .ofx-cur",{{x:150,y:660,duration:0.35}},{q(save_at - 0.35)});')
    comp.js.append(f'tl.fromTo("{S} .ofx-btn",{{scale:1}},{{scale:0.94,duration:0.1,yoyo:true,repeat:1}},{q(save_at)});')
    comp.js.append(f'tl.to("{S} .ofx-form",{{opacity:0,x:-80,duration:0.3}},{q(offer_at)});')
    comp.js.append(f'tl.fromTo("{S} .ofx-offer",{{opacity:0,x:80}},{{opacity:1,x:0,duration:0.35}},{q(offer_at)});')
    comp.js.append(f'tl.set("{S} .ofx-cur",{{opacity:0}},{q(offer_at)});')
    comp.js.append(f'tl.fromTo("{S} .ofx-row.new",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35,ease:"back.out(1.6)"}},{q(offer_at + 0.5)});')
    comp.js.append(f'tl.fromTo("{S} .ofx-chips",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35}},{q(chips_at)});')


# ── siatka kopii ────────────────────────────────────────────────────────────
PG_CSS = """
.slate.pgx .slate-body{align-items:center}
.pgx-wrap{position:relative;width:880px;font-family:%s;text-align:left}
.pgx-head{display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:26px;color:#fff}
.pgx-head b{font-size:44px;font-weight:800} .pgx-head span{font-size:96px;font-weight:800;color:#2FD3A0;text-shadow:0 0 30px rgba(47,211,160,.4)}
.pgx-grid{display:grid;grid-template-columns:repeat(10,1fr);gap:10px}
.pgx-c{aspect-ratio:1;border-radius:14px;opacity:0;box-shadow:inset 0 -8px 0 rgba(0,0,0,.18)}
.pgx-foot{margin-top:28px;font-size:34px;color:#A7B8B1;text-align:center;opacity:0}
""" % FONT
PG_COLORS = ["#C9B79C", "#8E9AA6", "#6D5F55", "#B5544C", "#3F5E7A", "#7E8F6A", "#D8D2C4", "#4A4A4A", "#A88A5C", "#5C7A78"]


def pile_grid(comp, ev, start, end):
    count = ev.get("count", 100)
    cells = "".join(f'<i class="pgx-c" style="background:{PG_COLORS[(i * 7) % len(PG_COLORS)]}"></i>' for i in range(count))
    inner = (f'<div class="pgx-wrap"><div class="pgx-head"><b>{esc(ev.get("label", "Kopie"))}</b><span class="pgx-n">0</span></div>'
             f'<div class="pgx-grid">{cells}</div><div class="pgx-foot">{esc(ev.get("foot", ""))}</div></div>')
    sid = own_slate(comp, start, end, "pgx", PG_CSS, inner, pip=False)
    q, S = comp.q, f"#{sid}"
    run = max(0.8, min(2.2, end - start - 1.2))
    comp.js.append(f'tl.fromTo("{S} .pgx-c",{{opacity:0,scale:0.4}},{{opacity:1,scale:1,duration:0.18,stagger:{round(run / count, 4)}}},{q(start + 0.2)});')
    comp.js.append(f'(function(){{var o={{v:0}},e=document.querySelector("{S} .pgx-n");tl.to(o,{{v:{count},duration:{q(run)},ease:"none",'
                   f'onUpdate:function(){{if(e)e.textContent=Math.round(o.v)}}}},{q(start + 0.2)});}})();')
    comp.js.append(f'tl.fromTo("{S} .pgx-foot",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35}},{q(start + 0.3 + run)});')


# ── master prompt ───────────────────────────────────────────────────────────
MP_CSS = """
.slate.mpx .slate-body{align-items:center}
.mpx-win{position:relative;width:900px;height:1300px;border-radius:36px;background:#212121;overflow:hidden;text-align:left;font-family:%s;color:#ECECEC;
  box-shadow:0 40px 100px rgba(0,0,0,.6)}
.mpx-top{position:absolute;left:0;right:0;top:0;height:96px;display:flex;align-items:center;gap:16px;padding:0 34px;border-bottom:1px solid #333;font-size:32px;font-weight:700;background:#212121;z-index:3}
.mpx-top .logo{font-size:44px}
.mpx-tag{margin-left:auto;padding:8px 18px;border-radius:14px;background:#0F3D2F;color:#2FD3A0;font-size:24px;font-weight:800;opacity:0}
.mpx-view{position:absolute;left:0;right:0;top:96px;bottom:150px;overflow:hidden}
.mpx-doc{position:absolute;left:34px;right:34px;top:24px;transform-origin:100%% 0;background:#303030;border-radius:28px;padding:30px 32px;font-size:27px;line-height:1.42;white-space:pre-wrap}
.mpx-doc .h{display:inline;font-weight:800;color:#fff;border-radius:8px;padding:0 6px;margin:0 -6px}
.mpx-doc .k{font-weight:800;color:#2FD3A0}
.mpx-fade{position:absolute;left:0;right:0;bottom:150px;height:160px;background:linear-gradient(rgba(33,33,33,0),#212121);z-index:2}
.mpx-ai{position:absolute;left:34px;right:34px;top:560px;font-size:40px;line-height:1.4;opacity:0;z-index:2}
.mpx-ai b{color:#2FD3A0}
.mpx-in{position:absolute;left:30px;right:30px;bottom:30px;height:90px;border-radius:45px;background:#303030;color:#8E8E8E;font-size:30px;display:flex;align-items:center;padding:0 34px;z-index:3}
.mpx-send{margin-left:auto;width:58px;height:58px;border-radius:50%%;background:#ECECEC;color:#212121;font-size:32px;font-weight:900;display:flex;align-items:center;justify-content:center}
""" % FONT


def master_prompt(comp, ev, start, end):
    """Wklejony długi prompt: pojawia się cały naraz (wklejenie), przewija się do końca, kolejne nagłówki
    sekcji podświetlają się na swoich kotwicach; `send_at` zwija go w dymek i AI zadaje pierwsze pytanie."""
    from package import logo
    lines = ev["prompt"].split("\n")
    heads = ev.get("heads", [])          # [{"text": "Zasady rozmowy:", "at": "..."}]
    body = []
    for ln in lines:
        e = esc(ln)
        for k, h in enumerate(heads):
            if ln.strip().startswith(h["text"]):
                e = e.replace(esc(h["text"]), f'<span class="h" data-h="{k}">{esc(h["text"])}</span>', 1)
        for word in ev.get("keys", []):
            e = e.replace(esc(word), f'<span class="k">{esc(word)}</span>')
        body.append(e)
    words = len(ev["prompt"].split())
    inner = (f'<div class="mpx-win"><div class="mpx-top">{logo(ev.get("logo", "openai"), 44)}{esc(ev.get("app", "ChatGPT"))}'
             f'<span class="mpx-tag">Wklejono · {words} słów</span></div>'
             f'<div class="mpx-view"><div class="mpx-doc">{chr(10).join(body)}</div></div><div class="mpx-fade"></div>'
             f'<div class="mpx-ai">{ev.get("reply", "")}</div>'
             f'<div class="mpx-in"><span>{esc(ev.get("input", "Zapytaj o cokolwiek"))}</span><span class="mpx-send">↑</span></div></div>')
    sid = own_slate(comp, start, end, "mpx", MP_CSS, inner, pip=False)
    q, S = comp.q, f"#{sid}"
    paste = start + 0.35
    send = anchor(comp, ev.get("send_at"), start, end - 2.2)
    comp.js.append(f'tl.fromTo("{S} .mpx-doc",{{clipPath:"inset(0 0 100% 0)"}},{{clipPath:"inset(0 0 0% 0)",duration:0.35,ease:"power2.out"}},{q(paste)});')
    comp.js.append(f'tl.fromTo("{S} .mpx-tag",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:0.25}},{q(paste + 0.3)});')
    # przewijanie do końca promptu w czasie do wysłania (wysokość liczona w przeglądarce, seek-safe)
    comp.js.append(f'(function(){{var d=document.querySelector("{S} .mpx-doc"),v=document.querySelector("{S} .mpx-view");'
                   f'var dy=d&&v?Math.max(0,d.offsetHeight+48-v.offsetHeight):0;'
                   f'tl.fromTo(d,{{y:0}},{{y:-dy,duration:{q(max(1.0, send - paste - 0.9))},ease:"none"}},{q(paste + 0.6)});}})();')
    for k, h in enumerate(heads):
        t = anchor(comp, h.get("at"), start, paste + 0.8 + k * 1.2)
        comp.js.append(f'tl.fromTo("{S} .h[data-h=\'{k}\']",{{backgroundColor:"rgba(47,211,160,0)",color:"#ffffff"}},'
                       f'{{backgroundColor:"rgba(47,211,160,0.9)",color:"#0E1F1A",duration:0.25}},{q(t)});')
    comp.js.append(f'tl.fromTo("{S} .mpx-send",{{scale:1}},{{scale:0.8,duration:0.12,yoyo:true,repeat:1}},{q(send - 0.2)});')
    # po wysłaniu: prompt wraca na górę i maleje do dymka „ja” po prawej (jak w ChatGPT), odpowiedź pod nim
    comp.js.append(f'tl.to("{S} .mpx-doc",{{y:0,scale:0.5,opacity:0.9,height:900,overflow:"hidden",duration:0.5,ease:"power3.inOut"}},{q(send)});')
    comp.js.append(f'tl.to("{S} .mpx-fade",{{opacity:0,duration:0.3}},{q(send)});')
    comp.js.append(f'tl.set("{S} .mpx-tag",{{opacity:0}},{q(send)});')
    comp.js.append(f'tl.fromTo("{S} .mpx-ai",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.35,ease:"power2.out"}},{q(send + 0.55)});')


# ── linia z przystankami ────────────────────────────────────────────────────
TL_GAP = 900
TL_CSS = """
.slate.tlx .slate-body{width:1080px;max-width:none;align-items:center;padding:0}
.tlx .series-tag{align-self:center}
.tlx-kick{font-family:%s;font-size:42px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#2FD3A0;text-align:center;margin:0 0 50px}
.tlx-view{position:relative;width:1080px;height:1250px;overflow:hidden}
.tlx-track{position:absolute;left:0;top:0;height:100%%}
.tlx-line{position:absolute;top:130px;height:10px;border-radius:4px;background:rgba(250,248,240,.16)}
.tlx-fill{position:absolute;top:130px;left:540px;height:10px;border-radius:4px;background:#2FD3A0;width:0;box-shadow:0 0 24px rgba(47,211,160,.6)}
.tlx-st{position:absolute;top:0;width:860px;margin-left:-430px;text-align:center;opacity:.28}
.tlx-node{margin:65px auto 0;width:140px;height:140px;border-radius:50%%;background:#1A2420;border:7px solid rgba(250,248,240,.25);color:#FAF8F0;font-size:66px;font-weight:900;
  display:flex;align-items:center;justify-content:center;position:relative;z-index:2}
.tlx-node.tlx-lg{width:180px;height:180px;margin-top:45px;border-radius:48px}
.tlx-lab{margin-top:54px;font-size:132px;font-weight:900;line-height:1.02;letter-spacing:-.02em;color:#FAF8F0}
.tlx-desc{margin-top:24px;font-size:54px;font-weight:500;line-height:1.3;color:rgba(250,248,240,.78)}
.tlx-chips{margin-top:60px;display:flex;flex-direction:column;align-items:center;gap:24px}
.tlx-chip{padding:24px 42px;border-radius:26px;background:#1A2420;border:3px solid rgba(47,211,160,.45);font-size:54px;font-weight:700;color:#FAF8F0;opacity:0}
.tlx-chip.acc{background:#2FD3A0;color:#0E1F1A;border-color:#2FD3A0}
.tlx-chips.row{flex-direction:row;flex-wrap:wrap;justify-content:center;gap:14px}
.tlx-chips.row{flex-direction:column;gap:10px} .tlx-chips.row .tlx-chip{padding:20px 40px;font-size:50px}
.tlx-arrow{color:#2FD3A0;font-size:46px;line-height:1;transform:rotate(90deg);font-weight:900;opacity:0;align-self:center}
""" % FONT


def tl_label_px(label):
    """Etykieta przystanku mieści się w 860 px: długie pojedyncze słowo („Pozycjonowanie”) maleje,
    kilka słów może zejść do dwóch linii (01.12 — „Pozycjonowanie” wychodziło poza ekran)."""
    longest = max(len(w) for w in label.split())
    one_line = len(label) if len(label) <= 13 else longest
    return int(min(132 if len(label) <= 13 else 100, 860 / (0.6 * max(one_line, 1))))


def timeline(comp, ev, start, end):
    """Kamera jedzie po linii: przystanek k wjeżdża na środek na swoją kotwicę, linia za nim się zapala,
    potem po kolei wchodzą jego chipy. Następny przystanek wystaje przyciemniony z prawej — widać, że jest dalej."""
    from package import logo
    stops = ev["stops"]   # [{"label","desc","at","logo","chips":[...], "chips_at":[...], "flow":bool}]
    n = len(stops)
    html_stops = []
    for k, st in enumerate(stops):
        chips = st.get("chips", [])
        if st.get("flow"):
            parts = []
            for i, c in enumerate(chips):
                if i:
                    parts.append('<span class="tlx-arrow">→</span>')
                parts.append(f'<span class="tlx-chip{" acc" if i == len(chips) - 1 else ""}" data-c="{i}">{esc(c)}</span>')
            chip_html = f'<div class="tlx-chips row">{"".join(parts)}</div>'
        else:
            chip_html = '<div class="tlx-chips">' + "".join(
                f'<span class="tlx-chip{" acc" if c.startswith("*") else ""}" data-c="{i}">{esc(c.lstrip("*"))}</span>' for i, c in enumerate(chips)) + '</div>'
        node = (f'<div class="tlx-node tlx-lg">{logo(st["logo"], 96)}</div>' if st.get("logo") else f'<div class="tlx-node">{k + 1}</div>')
        html_stops.append(f'<div class="tlx-st" data-k="{k}" style="left:{540 + k * TL_GAP}px">{node}'
                          f'<div class="tlx-lab" style="font-size:{tl_label_px(st["label"])}px">{esc(st["label"])}</div><div class="tlx-desc">{esc(st.get("desc", ""))}</div>{chip_html}</div>')
    width = 1080 + (n - 1) * TL_GAP
    inner = (f'<div class="tlx-kick">{esc(ev.get("kicker", ""))}</div><div class="tlx-view"><div class="tlx-track" style="width:{width}px">'
             f'<div class="tlx-line" style="left:540px;width:{(n - 1) * TL_GAP + 700}px"></div><div class="tlx-fill"></div>{"".join(html_stops)}</div></div>')
    sid = own_slate(comp, start, end, "tlx", TL_CSS, inner, pip=False)
    q, S = comp.q, f"#{sid}"
    span = end - start
    times = [anchor(comp, st.get("at"), start, start + 0.3 + k * span / n) for k, st in enumerate(stops)]
    times[0] = max(start + 0.25, times[0])
    for k, t in enumerate(times):
        move = max(start, t - 0.35)
        if k:
            comp.js.append(f'tl.to("{S} .tlx-track",{{x:{-k * TL_GAP},duration:0.7,ease:"power3.inOut"}},{q(move)});')
            comp.js.append(f'tl.to("{S} .tlx-fill",{{width:{k * TL_GAP},duration:0.7,ease:"power3.inOut"}},{q(move)});')
            comp.js.append(f'tl.to("{S} .tlx-st[data-k=\'{k - 1}\']",{{opacity:0.28,duration:0.4}},{q(move)});')
        comp.js.append(f'tl.to("{S} .tlx-st[data-k=\'{k}\']",{{opacity:1,duration:0.4}},{q(move + 0.2)});')
        lit = '{{borderColor:"#2FD3A0",boxShadow:"0 0 40px rgba(47,211,160,0.55)",duration:0.25}}' if stops[k].get("logo") else \
              '{{backgroundColor:"#2FD3A0",borderColor:"#2FD3A0",color:"#0E1F1A",duration:0.25}}'
        comp.js.append(f'tl.fromTo("{S} .tlx-st[data-k=\'{k}\'] .tlx-node",{{backgroundColor:"#1A2420",borderColor:"rgba(250,248,240,0.25)",color:"#FAF8F0"}},'
                       + lit.replace("{{", "{").replace("}}", "}") + f',{q(t)});')
        comp.js.append(f'tl.fromTo("{S} .tlx-st[data-k=\'{k}\'] .tlx-node",{{scale:0.6}},{{scale:1,duration:0.45,ease:"back.out(2)"}},{q(t)});')
        nxt = times[k + 1] - 0.4 if k + 1 < n else end - 0.3
        chips = stops[k].get("chips", [])
        anchors = stops[k].get("chips_at", [])
        for i in range(len(chips)):
            ct = anchor(comp, anchors[i], start, None) if i < len(anchors) else None
            if ct is None:
                ct = t + 0.5 + i * max(0.25, min(0.7, (nxt - t - 0.8) / max(1, len(chips))))
            comp.js.append(f'tl.fromTo("{S} .tlx-st[data-k=\'{k}\'] .tlx-chip[data-c=\'{i}\']",{{opacity:0,y:24,scale:0.9}},'
                           f'{{opacity:1,y:0,scale:1,duration:0.35,ease:"back.out(1.6)"}},{q(min(ct, nxt))});')
        if stops[k].get("flow"):
            comp.js.append(f'tl.fromTo("{S} .tlx-st[data-k=\'{k}\'] .tlx-arrow",{{opacity:0}},{{opacity:1,duration:0.2,stagger:0.3}},{q(t + 0.7)});')


# ── strona narzędzia ────────────────────────────────────────────────────────
SS_CSS = """
.slate.ssx .slate-body{align-items:center}
.ssx-kick{font-family:%s;font-size:34px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#2FD3A0;margin:0 0 30px;text-align:center}
.ssx-win{position:relative;width:960px;border-radius:30px;overflow:hidden;background:#fff;box-shadow:0 40px 100px rgba(0,0,0,.6);text-align:left}
.ssx-bar{height:78px;background:#EEF1EF;display:flex;align-items:center;gap:12px;padding:0 26px;border-bottom:1px solid #D8DEDA}
.ssx-bar i{width:16px;height:16px;border-radius:50%%;background:#D0D6D2}
.ssx-url{margin-left:18px;flex:1;height:48px;border-radius:24px;background:#fff;border:1px solid #D8DEDA;display:flex;align-items:center;gap:12px;padding:0 20px;font:500 26px/1 %s;color:#33413C}
.ssx-url img{width:28px;height:28px}
.ssx-view{position:relative;height:1180px;overflow:hidden}
.ssx-view > img{position:absolute;left:0;top:0;display:block;max-width:none}
.ssx-hl{position:absolute;border:5px solid #2FD3A0;border-radius:22px;box-shadow:0 0 0 9999px rgba(0,0,0,.35);opacity:0}
""" % (FONT, FONT)


def site_scroll(comp, ev, start, end):
    """`img` (względem packaging/brand), `url`, `icon` (favicon), `src_w` szerokość zrzutu, `scroll_to` px zrzutu,
    `highlight` [x, y, w, h] w px zrzutu + `highlight_at` — ramka na fragmencie (np. hasło strony)."""
    from package import BRAND
    from pathlib import Path
    img = Path(ev["img"]); name = img.name.replace("/", "-")
    comp.media[f"site-{name}"] = BRAND / img
    icon = ""
    if ev.get("icon"):
        comp.media[f"site-{Path(ev['icon']).name}"] = BRAND / ev["icon"]
        icon = f'<img src="media/site-{Path(ev["icon"]).name}" alt="">'
    zoom = ev.get("zoom", 1.0)          # >1: przybliżenie środka strony (hasło czytelne w pionie)
    k = 960 * zoom / ev.get("src_w", 1440)
    shift = -(960 * zoom - 960) / 2
    hl = ""
    if ev.get("highlight"):
        x, y, w, h = [v * k for v in ev["highlight"]]
        hl = f'<div class="ssx-hl" style="left:{x - 12 + shift:.0f}px;top:{y - 12:.0f}px;width:{w + 24:.0f}px;height:{h + 24:.0f}px"></div>'
    inner = ((f'<div class="ssx-kick">{esc(ev["kicker"])}</div>' if ev.get("kicker") else "")
             + f'<div class="ssx-win"><div class="ssx-bar"><i></i><i></i><i></i><div class="ssx-url">{icon}{esc(ev.get("url", ""))}</div></div>'
             f'<div class="ssx-view"><img class="ssx-page" src="media/site-{name}" alt="" style="width:{960 * zoom:.0f}px;left:{shift:.0f}px">{hl}</div></div>')
    sid = own_slate(comp, start, end, "ssx", SS_CSS, inner, pip=False)
    q, S = comp.q, f"#{sid}"
    hl_at = anchor(comp, ev.get("highlight_at"), start, start + 0.8) if ev.get("highlight") else None
    page_h = ev.get("src_h", 2400) * k
    dy = min(ev.get("scroll_to", 0) * k, max(0, page_h - 1180))   # nie przewijać poza zrzut (biała pustka)
    if dy:
        t0 = (hl_at + 1.4) if hl_at else start + 0.9
        comp.js.append(f'tl.fromTo("{S} .ssx-page, {S} .ssx-hl",{{y:0}},{{y:{-dy:.0f},duration:{q(max(0.8, end - t0 - 0.5))},ease:"power2.inOut"}},{q(t0)});')
    if hl_at:
        comp.js.append(f'tl.fromTo("{S} .ssx-hl",{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:0.35,ease:"power2.out"}},{q(hl_at)});')
        comp.js.append(f'tl.to("{S} .ssx-hl",{{opacity:0,duration:0.3}},{q(hl_at + 1.3)});')


MOCKUPS.update({"task_pile": task_pile, "steps": steps, "ai_chat": ai_chat, "dictation": dictation,
                "om_field": om_field, "pile_grid": pile_grid,
                "master_prompt": master_prompt, "timeline": timeline, "site_scroll": site_scroll})
