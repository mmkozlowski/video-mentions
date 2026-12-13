#!/usr/bin/env python3
"""Próbki animacji nad gotową rolką: fragment 10–20 s gotowego renderu + nowa warstwa ruchu (HyperFrames).

MK 13.12: „utwórz do moich reelsów … więcej animacji z Higgsfield, gdzie będą animacje, ikony, tak żeby bardziej
zainteresować w danym temacie; zrób próbki dla różnych”. Trzy style do porównania, zanim któryś wejdzie do
package.py jako typ zdarzenia storyboardu:

  A  icons   animowane ikony, logo narzędzi i rysowane strzałki obok mówiącego (nie na twarzy)
  B  count   kinetyczna typografia liczby — liczenie zsynchronizowane ze słowami, uderzenie na końcu
  C  insert  wstawka-animacja AI (Higgsfield, 3–4 s) w oknie twarzy + oznaczenie „Ujęcie wygenerowane przez AI”

Warstwa leży NAD gotowym plikiem ze Studia (final/samples/<id>__reels-F.mp4): głos, napisy, plansze i muzyka
zostają nietknięte, twarzy nie generujemy ani nie poprawiamy. Strefy: okno twarzy y < 1000 px (napisy rolki
siedzą ok. 1060–1140 px), plakat i panel poniżej 1260 px nie są zasłaniane.

Kotwice czasu („at”) to słowa z transkrypcji GOTOWEGO pliku („trzy”, „trzy#2” = drugie wystąpienie) albo sekundy
osi rolki. Transkrypcja: build/motion-samples/<id>.words.json (mlx_whisper, tworzona przy pierwszym uruchomieniu).

  python3 tools/motion_samples.py packaging/motion-samples/r2711-a2--A.json --out ~/tailnet-pliki/x/
"""
import argparse
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from package import BRAND, GSAP, PALETTES, SFX_DIR, add_sfx, hf  # noqa: E402
from sources import BUILD, PROJECT  # noqa: E402

FINALS = Path.home() / "Media/flowbiz-wideo/projects/recording-library/final/samples"
W, H, FPS = 1080, 1920, 30
PAL = PALETTES["F"]


def reel_words(clip, src):
    """Słowa gotowego pliku (oś rolki). Transkrybujemy finał, nie surówkę — plansze i tempo 1,05× już są w nim."""
    cache = BUILD / "motion-samples" / f"{clip}.words.json"
    if cache.exists():
        return json.loads(cache.read_text())
    cache.parent.mkdir(parents=True, exist_ok=True)
    wav = cache.parent / f"{clip}-audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", str(wav)], check=True)
    subprocess.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                    "--word-timestamps", "True", "--output-format", "json", "--output-dir", str(cache.parent)],
                   check=True, capture_output=True)
    raw = json.loads(wav.with_suffix(".json").read_text())
    words = [{"w": w["word"].strip(" ,.?!").lower(), "start": w["start"], "end": w["end"]}
             for seg in raw["segments"] for w in seg["words"]]
    cache.write_text(json.dumps(words, ensure_ascii=False, indent=0))
    return words


class Clock:
    def __init__(self, words, offset):
        self.words, self.offset = words, offset

    def at(self, value):
        """Kotwica → sekunda osi PRÓBKI (fragment zaczyna się w 0)."""
        if isinstance(value, (int, float)):
            return round(value - self.offset, 3)
        word, _, nth = str(value).lower().partition("#")
        hits = [w for w in self.words if w["w"] == word and w["start"] >= self.offset - 0.05]
        if len(hits) < int(nth or 1):
            raise SystemExit(f"kotwica „{value}” nie występuje we fragmencie")
        return round(hits[int(nth or 1) - 1]["start"] - self.offset, 3)


def logo_svg(name, color):
    svg = (BRAND / "logos" / f"{name}.svg").read_text()
    return svg.replace("<svg ", f'<svg fill="{color}" ', 1)


ICONS = {   # obrysy w stylu lucide (24×24), bez znaków towarowych
    "question": '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
    "message": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "pointer": '<path d="M18 11V6a2 2 0 0 0-4 0v0"/><path d="M14 10V4a2 2 0 0 0-4 0v2"/><path d="M10 10.5V6a2 2 0 0 0-4 0v8"/>'
               '<path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
}


def icon(name, size, color, stroke=2.2):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


class Sample:
    def __init__(self, spec, clock, dur):
        self.spec, self.clock, self.dur = spec, clock, dur
        self.html, self.js, self.media, self.n = [], [], {}, 0
        self.sfx = []   # (s osi próbki, plik w assets/sfx, szczyt dBFS) — moment = klatka, w której element się pojawia

    def cue(self, t, name, peak):
        """Efekt pod ruch (MK 13.12: „zsynchronizowany z klatką, w której coś się pojawia”). Głos ~−2…−6 dBFS,
        efekty −14…−24 dBFS jak SFX_FOR w package.py — wyraźnie pod mową."""
        if 0 <= t < self.dur:
            self.sfx.append((round(t, 3), str(SFX_DIR / name), peak))

    def uid(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    # ── A: dymki pytań, logo narzędzi jako klocki, strzałki rysowane na słowach ──
    def bubbles(self, el):
        for i, b in enumerate(el["items"]):
            bid, t = self.uid("bb"), self.clock.at(b["at"])
            big = b.get("big")
            size = 150 if big else 96
            inner = icon("question" if big else "message", size * 0.62, PAL["on_accent"] if big else PAL["accent"])
            text = f'<span class="bb-t">{html.escape(b["text"])}</span>' if b.get("text") else ""
            self.html.append(f'<div class="bubble{" big" if big else ""}" id="{bid}" style="left:{b["x"]}px;top:{b["y"]}px">'
                             f'{inner}{text}</div>')
            out = self.clock.at(el["until"])
            self.cue(t, "pop-1.mp3", -18 if big else -21)
            self.js.append(f'tl.fromTo("#{bid}",{{opacity:0,scale:.3,y:40,rotation:{-8 if i % 2 else 8}}},'
                           f'{{opacity:1,scale:1,y:0,rotation:0,duration:.42,ease:"back.out(2.2)"}},{t});'
                           f'tl.to("#{bid}",{{y:-14,duration:1.1,ease:"sine.inOut",yoyo:true,repeat:1}},{t + .42});'
                           f'tl.to("#{bid}",{{opacity:0,scale:.6,y:-60,duration:.3,ease:"power2.in"}},{out - .3});')

    def logo_stack(self, el):
        x, y0, gap, size = el["x"], el["y"], el.get("gap", 250), el.get("size", 172)
        out = self.clock.at(el["until"])
        ids = []
        for i, item in enumerate(el["items"]):
            lid, t = self.uid("lg"), self.clock.at(item["at"])
            y = y0 + i * gap
            ids.append((lid, y))
            self.html.append(f'<div class="block" id="{lid}" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px;'
                             f'background:{item.get("bg", "#fff")}"><div class="block-logo">{logo_svg(item["logo"], item.get("color", "#000"))}</div>'
                             f'<div class="block-label">{html.escape(item["label"])}</div></div>')
            self.cue(t, "whoosh-2.mp3", -22)
            self.cue(t + .3, "przycisk-2.mp3", -19)
            # klocek spada z góry i „siada” z odbiciem — jak klocek na klocku
            self.js.append(f'tl.fromTo("#{lid}",{{opacity:0,y:-260,rotation:{-14 + 14 * i}}},'
                           f'{{opacity:1,y:0,rotation:0,duration:.5,ease:"bounce.out"}},{t});')
        # strzałki między klockami, rysowane na słowie „razem” (stroke-dashoffset)
        link_at = self.clock.at(el["link_at"])
        for i in range(len(ids) - 1):
            aid = self.uid("ar")
            top = ids[i][1] + size + 10
            length = gap - size - 20
            self.html.append(f'<svg class="arrow" id="{aid}" style="left:{x + size / 2 - 30}px;top:{top}px" width="60" height="{length}" '
                             f'viewBox="0 0 60 {length}"><path d="M30 4 C 52 {length * .35}, 8 {length * .6}, 30 {length - 18}" '
                             f'pathLength="1" class="ar-line"/><path d="M16 {length - 30} L30 {length - 6} L44 {length - 30}" pathLength="1" class="ar-head"/></svg>')
            self.js.append(f'tl.set("#{aid}",{{opacity:1}},{link_at + i * .25});'
                           f'tl.fromTo("#{aid} .ar-line",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.35,ease:"power2.out"}},{link_at + i * .25});'
                           f'tl.fromTo("#{aid} .ar-head",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.15}},{link_at + i * .25 + .3});')
        self.cue(link_at, "whoosh-2.mp3", -23)
        pulse = self.clock.at(el.get("pulse_at", el["link_at"])) + .3
        self.cue(pulse, "sukces-2.mp3", -20)
        for lid, _ in ids:
            self.js.append(f'tl.to("#{lid}",{{boxShadow:"0 0 0 8px {PAL["accent"]}, 0 0 60px {PAL["accent_glow"]}",duration:.25,yoyo:true,repeat:1}},{pulse});'
                           f'tl.to("#{lid}",{{opacity:0,x:120,duration:.3,ease:"power2.in"}},{out - .3});')
        for i in range(len(ids) - 1):
            self.js.append(f'tl.to(".arrow",{{opacity:0,duration:.2}},{out - .3});')

    # ── B: liczenie ze słowami + uderzenie liczbą ──
    def count_row(self, el):
        n, y = len(el["words"]), el["y"]
        slot, gap = el.get("slot", 100), el.get("gap", 18)
        x0 = (W - (n * slot + (n - 1) * gap)) / 2
        out = self.clock.at(el["until"])
        sid = self.uid("scr")
        self.html.append(f'<div class="scrim" id="{sid}" style="top:{el.get("scrim_top", y - 330)}px;height:{el.get("scrim_h", 600)}px"></div>')
        self.js.append(f'tl.fromTo("#{sid}",{{opacity:0}},{{opacity:1,duration:.3}},{self.clock.at(el["words"][0]) - .05});'
                       f'tl.to("#{sid}",{{opacity:0,duration:.25}},{out - .25});')
        for i, word in enumerate(el["words"]):
            cid, t = self.uid("ct"), self.clock.at(word)
            self.html.append(f'<div class="slot" id="{cid}" style="left:{x0 + i * (slot + gap)}px;top:{y}px;width:{slot}px;height:{slot}px">'
                             f'<span>{i + 1}</span></div>')
            self.cue(t, "klik-2.mp3", -20)
            self.js.append(f'tl.fromTo("#{cid}",{{opacity:0,scale:.2}},{{opacity:1,scale:1,duration:.28,ease:"back.out(3)"}},{t});'
                           f'tl.fromTo("#{cid} span",{{scale:1.9}},{{scale:1,duration:.3,ease:"power3.out"}},{t});'
                           f'tl.to("#{cid}",{{opacity:0,y:30,duration:.22,ease:"power2.in"}},{out - .25 + i * .01});')
        # duża cyfra „licznik” nad rzędem zmienia się na każdym słowie
        big = self.uid("big")
        pos = el.get("big", {"left": 0, "top": y - 300, "width": W})
        self.html.append(f'<div class="bigcount" id="{big}" style="left:{pos['left']}px;top:{pos['top']}px;width:{pos['width']}px">'
                         + "".join(f'<b class="d{i + 1}">{i + 1}</b>' for i in range(n)) + '</div>')
        for i, word in enumerate(el["words"]):
            t = self.clock.at(word)
            nxt = self.clock.at(el["words"][i + 1]) if i + 1 < n else self.clock.at(el["slam"]["at"])
            self.js.append(f'tl.fromTo("#{big} .d{i + 1}",{{opacity:0,scale:1.8,filter:"blur(10px)"}},'
                           f'{{opacity:1,scale:1,filter:"blur(0px)",duration:.18,ease:"power3.out"}},{t});'
                           f'tl.to("#{big} .d{i + 1}",{{opacity:0,scale:.7,duration:.12}},{nxt - .02});')
        slam = el["slam"]
        st = self.clock.at(slam["at"])
        slid = self.uid("slam")
        self.cue(st, "puenta-4.mp3", -15)
        self.html.append(f'<div class="slam" id="{slid}" style="top:{slam.get("top", y - 300)}px;font-size:{slam.get("size", 210)}px;'
                         f'line-height:{round(slam.get("size", 210) * 1.2)}px">{html.escape(slam["text"])}'
                         f'<i class="slam-u"></i></div>')
        self.js.append(f'tl.fromTo("#{slid}",{{opacity:0,scale:2.6}},{{opacity:1,scale:1,duration:.22,ease:"power4.out"}},{st});'
                       f'tl.fromTo("#{slid} .slam-u",{{scaleX:0}},{{scaleX:1,duration:.3,ease:"power2.out"}},{st + .15});'
                       f'tl.fromTo("#root",{{x:-10}},{{x:0,duration:.25,ease:"elastic.out(1,.3)"}},{st});'
                       f'tl.to(".slot",{{opacity:0,scale:.4,y:40,duration:.1,stagger:.008,ease:"power2.in"}},{st - .06});'
                       f'tl.to("#{slid}",{{opacity:0,scale:.9,duration:.22}},{out - .25});')

    # ── C: wstawka AI w oknie twarzy ──
    def insert(self, el):
        iid, t, end = self.uid("ins"), self.clock.at(el["at"]), self.clock.at(el["until"])
        name = f"insert-{iid}.mp4"
        self.media[name] = PROJECT / el["file"]
        top, height = el.get("top", 0), el.get("height", 1240)
        self.html.append(f'<div class="insert" id="{iid}" style="top:{top}px;height:{height}px">'
                         f'<video id="{iid}-v" class="clip" src="media/{name}" muted playsinline data-start="{t}" '
                         f'data-duration="{round(end - t, 3)}" data-track-index="2"></video><div class="ins-fade"></div></div>'
                         f'<div class="ai-label" id="{iid}-ai" style="left:40px;top:318px"><span class="ai-dot">AI</span>'
                         f'Ujęcie wygenerowane przez AI</div>')
        self.cue(t, "whoosh-2.mp3", -20)
        self.cue(t + .1, "boom-sparkle-1.mp3", -22)
        self.js.append(f'tl.set("#{iid}",{{opacity:1}},{t});'
                       f'tl.fromTo("#{iid}",{{clipPath:"circle(0% at 50% 45%)"}},{{clipPath:"circle(85% at 50% 45%)",duration:.45,ease:"power3.out"}},{t});'
                       f'tl.fromTo("#{iid}-v",{{scale:1.12}},{{scale:1,duration:{round(end - t, 3)},ease:"none"}},{t});'
                       f'tl.fromTo("#{iid}-ai",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.3}},{t + .2});'
                       f'tl.to("#{iid}",{{clipPath:"inset(0% 0% 100% 0%)",duration:.35,ease:"power3.in"}},{end - .35});'
                       f'tl.to("#{iid}-ai",{{opacity:0,duration:.2}},{end - .3});'
                       f'tl.set("#{iid}",{{opacity:0}},{end});')

    # ── D: ekran, na którym coś się dzieje + przejścia (MK 13.12 o r2711-vc2: „brakuje przejść, brakuje ekranu,
    #    jak coś się dzieje, animacji”) ──
    def window(self, wid, top, version, rows, extra=""):
        """Okno prototypu w jasnym stylu makiet (jak okna systemu w rolkach). Treść neutralna — bez klientów."""
        m = PAL["mockup"]
        body = "".join(f'<div class="pw-row r{i + 1}"><b>{html.escape(r[0])}</b><span>{html.escape(r[1])}</span>'
                       f'<i class="pw-st{" st-on" if len(r) > 2 and r[2] else ""}">{html.escape(r[2] if len(r) > 2 else "")}</i></div>'
                       for i, r in enumerate(rows))
        return (f'<div class="pwin" id="{wid}" style="top:{top}px;background:{m["panel"]}">'
                f'<div class="pw-bar"><i></i><i></i><i></i><span>Prototyp · Zamówienia</span><em class="pw-ver">{version}</em></div>'
                f'<div class="pw-body">{body}</div>{extra}</div>')

    def docs_to_screen(self, el):
        """Stos stron wymagań (licznik 1→20) zamienia się w okno klikalnego prototypu, a na „klikalną” jest klik."""
        top, out = el["top"], self.clock.at(el["until"])
        t_docs, t_swap, t_click = self.clock.at(el["docs_at"]), self.clock.at(el["swap_at"]), self.clock.at(el["click_at"])
        did, cid, wid = self.uid("docs"), self.uid("cnt"), self.uid("pw")
        pages = "".join(f'<div class="page p{i}" style="transform:rotate({(i - 2) * 4}deg) translateX({(i - 2) * 18}px)">'
                        + "".join('<s></s>' for _ in range(7)) + '</div>' for i in range(5))
        self.html.append(f'<div class="docs" id="{did}" style="top:{top}px">{pages}'
                         f'<div class="docs-label">Wymagania: <b id="{cid}">1</b> str.</div></div>')
        self.html.append(self.window(wid, top, "v1", el["rows"],
                                     extra=f'<div class="tap" id="{wid}-tap"></div><div class="finger" id="{wid}-f">{icon("pointer", 96, "#0E1F1A", 1.8)}</div>'))
        self.cue(t_docs, "whoosh-2.mp3", -22)
        self.cue(t_docs + .3, "licznik-3.mp3", -24)
        self.cue(t_swap + .15, "whoosh-2.mp3", -20)
        self.cue(t_click, "klik-2.mp3", -14)
        self.js.append(f'tl.fromTo("#{did} .page",{{opacity:0,y:120,rotation:0}},{{opacity:1,y:0,duration:.35,stagger:.07,ease:"back.out(1.6)"}},{t_docs});'
                       f'tl.fromTo("#{did} .docs-label",{{opacity:0}},{{opacity:1,duration:.2}},{t_docs + .3});'
                       f'var c{cid}={{v:1}};tl.to(c{cid},{{v:20,duration:{max(.4, t_swap - t_docs - .5):.2f},ease:"power1.in",'
                       f'onUpdate:function(){{document.getElementById("{cid}").textContent=Math.round(c{cid}.v)}}}},{t_docs + .3});'
                       # przejście: strony odlatują w lewo z obrotem, okno wjeżdża z prawej z lekkim przechyłem
                       f'tl.to("#{did}",{{x:-1100,rotation:-12,opacity:0,duration:.4,ease:"power3.in"}},{t_swap - .1});'
                       f'tl.fromTo("#{wid}",{{opacity:0,x:1000,rotationY:-35}},{{opacity:1,x:0,rotationY:0,duration:.5,ease:"power3.out"}},{t_swap + .15});'
                       f'tl.fromTo("#{wid}-f",{{opacity:0,x:260,y:200}},{{opacity:1,x:0,y:0,duration:.45,ease:"power2.out"}},{t_click - .45});'
                       f'tl.fromTo("#{wid}-tap",{{opacity:.9,scale:.2}},{{opacity:0,scale:2.4,duration:.5,ease:"power2.out"}},{t_click});'
                       f'tl.to("#{wid}-f",{{scale:.85,duration:.08,yoyo:true,repeat:1}},{t_click});'
                       f'tl.to("#{wid} .r2",{{backgroundColor:"#DDF7EE",duration:.15}},{t_click + .05});'
                       f'tl.to("#{wid}",{{opacity:0,y:80,duration:.3,ease:"power2.in"}},{out - .3});')

    def whip(self, el):
        """Przejście na cięciu w gotowym pliku: pas światła w kolorze akcentu przecina kadr po skosie (0,4 s)."""
        for at in el["at"]:
            t, wid = self.clock.at(at), self.uid("wh")
            self.html.append(f'<div class="whip" id="{wid}"></div>')
            self.cue(t - .15, "whoosh-2.mp3", -19)
            self.js.append(f'tl.fromTo("#{wid}",{{opacity:1,xPercent:-160}},{{xPercent:160,duration:.42,ease:"power2.inOut"}},{t - .21});'
                           f'tl.set("#{wid}",{{opacity:0}},{t + .22});')

    def proto_screen(self, el):
        """Okno prototypu pod planszą: palec wskazuje błąd → komentarz → v1 przekreślone → v2 z poprawką → „1 h”."""
        top, t0, out = el["top"], self.clock.at(el["at"]), self.clock.at(el["until"])
        t_point, t_note = self.clock.at(el["point_at"]), self.clock.at(el["note_at"])
        t_fail, t_fix, t_hour = self.clock.at(el["fail_at"]), self.clock.at(el["fix_at"]), self.clock.at(el["hour_at"])
        v1, v2 = self.uid("pw"), self.uid("pw")
        self.html.append(self.window(v1, top, "v1", el["rows"],
                                     extra=f'<div class="tap" id="{v1}-tap"></div><div class="finger" id="{v1}-f">{icon("pointer", 96, "#0E1F1A", 1.8)}</div>'
                                           f'<div class="note" id="{v1}-n">{html.escape(el["note"])}</div><div class="stamp" id="{v1}-x">v1 ✕</div>'))
        self.html.append(self.window(v2, top, "v2", el["rows_v2"],
                                     extra=f'<div class="hour" id="{v2}-h">{icon("clock", 40, PAL["on_accent"], 2.6)}<span>{html.escape(el["hour"])}</span></div>'))
        for at, name, peak in ((t0, "przycisk-2.mp3", -20), (t_point, "klik-2.mp3", -14), (t_note, "powiadomienie-3.mp3", -18),
                               (t_fail, "glitch-4.mp3", -19), (t_fix, "whoosh-2.mp3", -21), (t_fix + .3, "sukces-2.mp3", -19),
                               (t_hour, "pop-1.mp3", -18)):
            self.cue(at, name, peak)
        self.js.append(f'tl.fromTo("#{v1}",{{opacity:0,y:160,scale:.92}},{{opacity:1,y:0,scale:1,duration:.45,ease:"back.out(1.4)"}},{t0});'
                       f'tl.fromTo("#{v1}-f",{{opacity:0,x:300,y:220}},{{opacity:1,x:0,y:0,duration:.5,ease:"power2.out"}},{t_point - .5});'
                       f'tl.fromTo("#{v1}-tap",{{opacity:.9,scale:.2}},{{opacity:0,scale:2.4,duration:.5}},{t_point});'
                       f'tl.to("#{v1} .r2",{{boxShadow:"inset 0 0 0 4px #E0475B",duration:.15}},{t_point});'
                       f'tl.fromTo("#{v1}-n",{{opacity:0,scale:.4,y:20}},{{opacity:1,scale:1,y:0,duration:.35,ease:"back.out(2.4)"}},{t_note});'
                       f'tl.fromTo("#{v1}-x",{{opacity:0,scale:2.4,rotation:-18}},{{opacity:1,scale:1,rotation:-8,duration:.25,ease:"power4.out"}},{t_fail});'
                       # zamiana wersji: v1 obraca się krawędzią, z drugiej strony wychodzi v2
                       f'tl.to("#{v1}",{{rotationY:90,duration:.25,ease:"power2.in"}},{t_fix - .25});'
                       f'tl.set("#{v1}",{{opacity:0}},{t_fix});'
                       f'tl.fromTo("#{v2}",{{opacity:1,rotationY:-90}},{{rotationY:0,duration:.3,ease:"power2.out"}},{t_fix});'
                       f'tl.fromTo("#{v2} .r2 .pw-st",{{opacity:0,scale:.3}},{{opacity:1,scale:1,duration:.3,ease:"back.out(3)"}},{t_fix + .3});'
                       f'tl.fromTo("#{v2}-h",{{opacity:0,scale:.3,rotation:20}},{{opacity:1,scale:1,rotation:0,duration:.35,ease:"back.out(2.5)"}},{t_hour});'
                       f'tl.to("#{v2}",{{opacity:0,y:80,duration:.3,ease:"power2.in"}},{out - .3});')

    def build(self):
        for el in self.spec["elements"]:
            getattr(self, el["type"])(el)
        p = PAL
        css = (BRAND / "fonts" / "fonts.css").read_text() + f"""
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#000;font-family:'Plus Jakarta Sans',sans-serif;-webkit-font-smoothing:antialiased}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden}}
#base{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:0}}
.bubble{{position:absolute;z-index:4;opacity:0;display:flex;align-items:center;gap:14px;padding:18px 26px 18px 20px;border-radius:40px 40px 40px 8px;
  background:rgba(7,27,21,.86);border:3px solid {p['accent']};box-shadow:0 0 34px {p['accent_glow']};color:#fff;font-weight:800;font-size:40px}}
.bubble.big{{padding:16px;border-radius:50%;background:{p['accent']};border:none;box-shadow:0 0 70px {p['accent_glow']}}}
.block{{position:absolute;z-index:4;opacity:0;border-radius:36px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;
  box-shadow:0 16px 40px rgba(0,0,0,.45)}}
.block-logo svg{{width:84px;height:84px;display:block}}
.block-label{{font-size:27px;font-weight:800;color:#0E1F1A}}
.arrow{{position:absolute;z-index:3;opacity:0;overflow:visible}}
.arrow path{{fill:none;stroke:{p['accent']};stroke-width:7;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;filter:drop-shadow(0 0 10px {p['accent_glow']})}}
.scrim{{position:absolute;left:0;right:0;z-index:2;opacity:0;background:linear-gradient(180deg,rgba(7,27,21,0),rgba(7,27,21,.78) 40%,rgba(7,27,21,.78) 75%,rgba(7,27,21,0))}}
.slot{{position:absolute;z-index:4;opacity:0;border-radius:22px;border:4px solid {p['accent']};background:rgba(7,27,21,.9);color:#fff;
  display:flex;align-items:center;justify-content:center;font-weight:900;font-size:54px;box-shadow:0 0 26px {p['accent_glow']}}}
.slot span{{display:block}}
.bigcount{{position:absolute;height:260px;z-index:4;text-align:center}}
.bigcount b{{position:absolute;left:0;right:0;opacity:0;font-size:240px;line-height:260px;font-weight:900;color:{p['accent']};text-shadow:0 0 60px {p['accent_glow']}}}
.slam{{position:absolute;left:0;right:0;z-index:5;opacity:0;text-align:center;font-size:210px;line-height:260px;font-weight:900;letter-spacing:-.04em;color:#fff;
  text-shadow:0 8px 40px rgba(0,0,0,.6)}}
.slam-u{{position:absolute;left:280px;right:280px;bottom:6px;height:16px;border-radius:8px;background:{p['accent']};transform-origin:left;box-shadow:0 0 30px {p['accent_glow']}}}
.insert{{position:absolute;left:0;width:{W}px;z-index:3;opacity:0;overflow:hidden;background:#000}}
.insert video{{width:100%;height:100%;object-fit:cover;display:block}}
.ins-fade{{position:absolute;left:0;right:0;bottom:0;height:200px;background:linear-gradient(180deg,rgba(7,27,21,0),{p['bg']})}}
.ai-label{{position:absolute;z-index:6;opacity:0;display:flex;align-items:center;gap:12px;font-size:24px;font-weight:600;padding:10px 18px 10px 10px;border-radius:40px;background:rgba(0,0,0,.62);color:#fff}}
.ai-dot{{background:#fff;color:#000;font-weight:800;font-size:20px;padding:4px 10px;border-radius:20px}}
.docs{{position:absolute;left:0;right:0;height:440px;z-index:4}}
.page{{position:absolute;left:390px;top:20px;width:300px;height:380px;border-radius:14px;background:#fff;opacity:0;box-shadow:0 14px 40px rgba(0,0,0,.45);padding:44px 34px}}
.page s{{display:block;height:14px;margin-bottom:22px;border-radius:7px;background:#D3DED9;text-decoration:none}}
.page s:nth-child(3n){{width:62%}}
.docs-label{{position:absolute;left:0;right:0;top:-70px;text-align:center;opacity:0;font-size:44px;font-weight:800;color:#fff}}
.docs-label b{{color:{p['accent']};font-variant-numeric:tabular-nums}}
.pwin{{position:absolute;left:70px;width:940px;z-index:4;opacity:0;border-radius:26px;overflow:visible;box-shadow:0 24px 60px rgba(0,0,0,.55),0 0 0 3px {p['accent']};transform-perspective:1400px}}
.pw-bar{{display:flex;align-items:center;gap:12px;height:66px;padding:0 26px;border-bottom:2px solid #D3DED9;border-radius:26px 26px 0 0;background:#EEF4F1}}
.pw-bar i{{width:16px;height:16px;border-radius:50%;background:#C9D6D0}}
.pw-bar span{{margin-left:14px;font-size:28px;font-weight:800;color:#0E1F1A}}
.pw-ver{{margin-left:auto;font-style:normal;font-size:24px;font-weight:800;padding:6px 16px;border-radius:20px;background:#0E1F1A;color:#fff}}
.pw-body{{padding:16px 22px 22px}}
.pw-row{{display:flex;align-items:center;gap:22px;height:82px;padding:0 20px;border-radius:14px;font-size:30px;color:#0E1F1A}}
.pw-row + .pw-row{{border-top:2px solid #EEF4F1}}
.pw-row b{{font-weight:800;width:200px;color:#14795E}}
.pw-row span{{flex:1}}
.pw-st{{font-style:normal;font-size:24px;font-weight:800;padding:6px 16px;border-radius:18px}}
.pw-st.st-on{{background:{p['accent']};color:{p['on_accent']}}}
.tap{{position:absolute;left:560px;top:205px;width:90px;height:90px;margin:-45px;border-radius:50%;border:6px solid {p['accent']};opacity:0;z-index:6}}
.finger{{position:absolute;left:520px;top:200px;opacity:0;z-index:7;filter:drop-shadow(0 6px 10px rgba(0,0,0,.35))}}
.finger svg{{fill:#fff}}
.note{{position:absolute;right:24px;top:118px;opacity:0;z-index:8;padding:16px 24px;border-radius:22px 22px 6px 22px;background:#FFE58A;color:#0E1F1A;font-size:32px;font-weight:800;box-shadow:0 10px 30px rgba(0,0,0,.35)}}
.stamp{{position:absolute;left:30px;bottom:-40px;opacity:0;z-index:8;padding:8px 26px;border:7px solid #E0475B;border-radius:16px;color:#E0475B;font-size:56px;font-weight:900;background:rgba(255,255,255,.92)}}
.hour{{position:absolute;right:-16px;top:-80px;opacity:0;z-index:8;display:flex;align-items:center;gap:12px;padding:12px 26px;border-radius:40px;background:{p['accent']};color:{p['on_accent']};font-size:40px;font-weight:900;box-shadow:0 0 50px {p['accent_glow']}}}
.whip{{position:absolute;top:-300px;left:0;width:520px;height:2520px;z-index:9;opacity:0;transform:rotate(18deg);
  background:linear-gradient(90deg,rgba(47,211,160,0),rgba(47,211,160,.55) 35%,rgba(255,255,255,.95) 50%,rgba(47,211,160,.55) 65%,rgba(47,211,160,0))}}
"""
        return (f'<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width={W}, height={H}">'
                f'<style>{css}</style></head><body><div id="root" data-composition-id="sample" data-start="0" data-width="{W}" '
                f'data-height="{H}" data-duration="{self.dur}">'
                f'<video id="base" src="media/base.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{self.dur}" data-track-index="0"></video>'
                f'{"".join(self.html)}</div><script src="vendor/gsap.min.js"></script><script>'
                f'var tl=gsap.timeline({{paused:true}});{"".join(self.js)}window.__timelines["sample"]=tl;</script></body></html>')


def cut(src, start, dur, out):
    """Fragment gotowego pliku — ponowne kodowanie, żeby start był klatkowo dokładny (keyframe nie wypada na granicy)."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out", required=True, help="katalog wyników (przed/po)")
    ap.add_argument("--snapshot", nargs="*", type=float, help="tylko klatki kontrolne (sekundy osi próbki)")
    ap.add_argument("--reuse", action="store_true", help="obraz z poprzedniego renderu (build/…/render.mp4), tylko dźwięk od nowa")
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text())
    clip, (f0, f1) = spec["clip"], spec["fragment"]
    src = FINALS / f"{clip}__reels-F.mp4"
    dur = round(f1 - f0, 3)
    name = f"{clip}--{spec['style']}"
    folder = BUILD / "motion-samples" / name
    for sub in ("media", "vendor", "fonts"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    shutil.copy(GSAP, folder / "vendor" / "gsap.min.js")
    for font in [*(BRAND / "fonts").glob("*.woff2"), *(BRAND / "fonts").glob("*.ttf")]:
        shutil.copy(font, folder / "fonts" / font.name)
    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    before = out / f"{name}__przed.mp4"
    cut(src, f0, dur, before)
    shutil.copy(before, folder / "media" / "base.mp4")
    sample = Sample(spec, Clock(reel_words(clip, src), f0), dur)
    (folder / "index.html").write_text(sample.build())
    for media_name, path in sample.media.items():
        shutil.copy(path, folder / "media" / media_name)
    if a.snapshot is not None:
        r = hf(["snapshot", ".", "--at", ",".join(str(t) for t in a.snapshot)], folder)
        print(r.stdout[-1500:], r.stderr[-1500:])
        return
    raw = folder / "render.mp4"
    r = hf(["render", ".", "-o", str(raw), "--fps", str(FPS), "--quality", "high"], folder) if not (a.reuse and raw.exists()) else None
    if r and r.returncode:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    after = out / f"{name}__po.mp4"
    # dźwięk 1:1 z gotowego pliku (render HyperFrames przepuszcza go, ale bierzemy oryginał bez drugiego kodowania)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-i", str(before), "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy",
                    "-movflags", "+faststart", str(after)], check=True)
    plan = sorted(sample.sfx)
    if spec.get("jingle"):   # jingiel kanału na planszy końcowej (MK 13.12: „może jakiś jingiel jeszcze raz”)
        jingle = spec["jingle"]
        plan.append((sample.clock.at(jingle["at"]), str(PROJECT / jingle["file"]), jingle.get("peak", -12)))
    if plan:
        wav = add_sfx(before, plan, folder / "mix-sfx.wav")
        with_sfx = out / f"{name}__po-dzwiek.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(after), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(with_sfx)], check=True)
        (folder / "sfx-plan.json").write_text(json.dumps(plan, indent=0))
        print(f"   efekty: {len(plan)} → {with_sfx.name}")
    print(f"   → {before.name}, {after.name}")


if __name__ == "__main__":
    main()
