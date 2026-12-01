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
""" % FONT


def dictation(comp, ev, start, end):
    short = esc(ev.get("short", "napisz ofertę"))
    words = ev["long"].split()
    long_html = " ".join(f'<span class="w">{esc(w)}</span>' for w in words)
    bars = "".join("<i></i>" for _ in range(14))
    inner = (f'<div class="dcx-win"><div class="dcx-bar"><i></i><i></i><i></i><span>{esc(ev.get("app", "Czat AI"))}</span></div>'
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


MOCKUPS.update({"task_pile": task_pile, "steps": steps, "ai_chat": ai_chat, "dictation": dictation,
                "om_field": om_field, "pile_grid": pile_grid})
