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
from package import (BRAND, FLASH_MAX_REEL, FLASH_MIN_GAP, GSAP, PALETTES, SFX_DIR, add_sfx, flash_times, hf,  # noqa: E402
                     require_licensed_music)
from sources import BUILD, LIBRARY, PROJECT  # noqa: E402

FINALS = Path.home() / "Media/flowbiz-wideo/projects/recording-library/final/samples"
W, H, FPS = 1080, 1920, 30
PAL = PALETTES["F"]


def reel_words(clip, src):
    """Słowa gotowego pliku (oś rolki). Transkrybujemy finał, nie surówkę — plansze i tempo 1,05× już są w nim."""
    # 14.12: klucz = plik bazy, nie id klipu — pion i zajawka 4:5 tego samego klipu mają inne osie czasu
    stem = Path(src).name.split(".mp4")[0]
    cache = BUILD / "motion-samples" / (f"{clip}.words.json" if stem == f"{clip}__reels-F" else f"{stem}.words.json")
    if cache.exists() and cache.stat().st_mtime >= Path(src).stat().st_mtime:   # nowa baza po poprawce cięć → nowa transkrypcja
        return json.loads(cache.read_text())
    cache.parent.mkdir(parents=True, exist_ok=True)
    wav = cache.parent / f"{cache.name[:-len('.words.json')]}-audio.wav"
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
    def __init__(self, words, offset, duration=None):
        self.words, self.offset, self.duration = words, offset, duration

    def at(self, value):
        """Kotwica → sekunda osi PRÓBKI (fragment zaczyna się w 0). `"end-3.53"` = 3,53 s przed końcem całej rolki
        (start planszy końcowej) — przeżywa zmianę cięć oryginału, w przeciwieństwie do sekundy bezwzględnej."""
        if isinstance(value, (int, float)):
            return round(value - self.offset, 3)
        if str(value).startswith("end-") and self.duration:
            return round(self.duration - float(str(value)[4:]) - self.offset, 3)
        word, _, nth = str(value).lower().partition("#")
        hits = [w for w in self.words if w["w"] == word and w["start"] >= self.offset - 0.05]
        if len(hits) < int(nth or 1):
            raise SystemExit(f"kotwica „{value}” nie występuje we fragmencie")
        return round(hits[int(nth or 1) - 1]["start"] - self.offset, 3)


def logo_svg(name, color):
    svg = (BRAND / "logos" / f"{name}.svg").read_text()
    return svg.replace("<svg ", f'<svg fill="{color}" ', 1)


ICONS = {   # obrysy w stylu lucide (24×24), bez znaków towarowych
    "factory": '<path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M17 18h1"/><path d="M12 18h1"/><path d="M7 18h1"/>',
    "question": '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
    "message": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "pointer": '<path d="M18 11V6a2 2 0 0 0-4 0v0"/><path d="M14 10V4a2 2 0 0 0-4 0v2"/><path d="M10 10.5V6a2 2 0 0 0-4 0v8"/>'
               '<path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "sparkles": '<path d="M9.9 15.5A2 2 0 0 0 8.5 14.1l-6.1-1.6a.5.5 0 0 1 0-1l6.1-1.6a2 2 0 0 0 1.4-1.4l1.6-6.1a.5.5 0 0 1 1 0l1.6 6.1a2 2 0 0 0 1.4 1.4l6.1 1.6a.5.5 0 0 1 0 1l-6.1 1.6a2 2 0 0 0-1.4 1.4l-1.6 6.1a.5.5 0 0 1-1 0z"/>',
    "code": '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
    "book": '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>',
    "cart": '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2 2h3l2.7 12.4a2 2 0 0 0 2 1.6h9.7a2 2 0 0 0 2-1.6L23 6H6"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "refresh": '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M8 16H3v5"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "printer": '<path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
    "ruler": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.4 2.4 0 0 1 0-3.4l2.6-2.6a2.4 2.4 0 0 1 3.4 0z"/><path d="m14.5 12.5 2-2"/><path d="m11.5 9.5 2-2"/><path d="m8.5 6.5 2-2"/><path d="m17.5 15.5 2-2"/>',
    "swatch": '<circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2a10 10 0 0 0 0 20c.9 0 1.7-.8 1.7-1.7 0-.4-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1a1.6 1.6 0 0 1 1.6-1.7h2A5.6 5.6 0 0 0 22 11c0-5-4.5-9-10-9z"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
}


def icon(name, size, color, stroke=2.2):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


class Sample:
    def __init__(self, spec, clock, dur):
        self.spec, self.clock, self.dur = spec, clock, dur
        self.html, self.js, self.media, self.n = [], [], {}, 0
        self.beats = []   # chwile zmiany obrazu bez dźwięku (punch) — do kontroli rytmu
        self.sfx = []   # (s osi próbki, plik w assets/sfx, szczyt dBFS) — moment = klatka, w której element się pojawia
        # błyski bazy (package.py stage → flashes.json), żeby whip liczył się do tego samego odstępu i limitu
        flashes = BUILD / "packaging" / spec.get("clip", "") / f"{spec.get('format', 'reels')}-F" / "flashes.json"
        self.base_flashes = json.load(open(flashes)) if flashes.exists() else []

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
        x0 = el.get("x", (W - (n * slot + (n - 1) * gap)) / 2)
        out = self.clock.at(el["until"])
        if el.get("scrim", True):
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
        if el.get("big") is False:
            return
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
    def window(self, wid, top, version, rows, extra="", title="Prototyp · Zamówienia"):
        """Okno prototypu w jasnym stylu makiet (jak okna systemu w rolkach). Treść neutralna — bez klientów."""
        m = PAL["mockup"]
        body = "".join(f'<div class="pw-row r{i + 1}"><b>{html.escape(r[0])}</b><span>{html.escape(r[1])}</span>'
                       f'<i class="pw-st{" st-on" if len(r) > 2 and r[2] else ""}">{html.escape(r[2] if len(r) > 2 else "")}</i></div>'
                       for i, r in enumerate(rows))
        return (f'<div class="pwin" id="{wid}" style="top:{top}px;background:{m["panel"]}">'
                f'<div class="pw-bar"><i></i><i></i><i></i><span>{html.escape(title)}</span>{f'<em class="pw-ver">{version}</em>' if version else ''}</div>'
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
        """Przejście na cięciu w gotowym pliku: pas światła w kolorze akcentu przecina kadr po skosie (0,4 s).
        17.12 MK: „tylko przy ewidentnym cięciu, a nie co chwilę” — package.flash_times: odstęp od błysków bazy
        (flashes.json z renderu bazy) i od siebie, łączny limit na rolkę; `"flash"` storyboardu jak w package.py."""
        wanted = [self.clock.at(at) for at in el["at"]]
        kept = flash_times(wanted, self.base_flashes, self.spec.get("flash"))
        if len(kept) < len(wanted):
            print(f"   whip: {len(kept)}/{len(wanted)} (odstęp {FLASH_MIN_GAP:.0f} s, limit {FLASH_MAX_REEL} z błyskami bazy {self.base_flashes})")
        self.base_flashes = [*self.base_flashes, *kept]
        for t in kept:
            wid = self.uid("wh")
            self.html.append(f'<div class="whip" id="{wid}"></div>')
            if el.get("sfx", True):   # broll w gotowym pliku ma już swój szum — bez dubla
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


    # ── partia rolek (13.12): elementy stylu D/A/B na całą rolkę ──
    def cover_image(self, el):
        """Okładka v3 (tools/reel_cover.py) jako klatka 0 rolki: pełny kadr przez `hold` s, potem szybkie przejście
        w rolkę — okładka do wyboru w Reels i w Shorts (wybór klatki), głos hooka gra od początku pod spodem."""
        cid = self.uid("ci")
        src = Path(el["img"]) if Path(el["img"]).is_absolute() else PROJECT / el["img"]
        name = f"{cid}{src.suffix}"
        self.media[name] = src
        hold = el.get("hold", 0.8)
        # MK 13.12: okładka jako górny panel nad żywym nagraniem (jak podział rolki), `h` = wysokość panelu
        style = f' style="height:{el["h"]}px"' if el.get("h") else ""
        self.html.append(f'<img class="coverimg" id="{cid}" src="media/{name}"{style}>')
        self.js.append(f'tl.set("#{cid}",{{opacity:1}},0);'
                       f'tl.to("#{cid}",{{opacity:0,scale:1.06,duration:.18,ease:"power2.in"}},{hold});')
        self.cue(hold - .05, "whoosh-2.mp3", -21)

    def product_cover(self, el):
        """Okładka z wyrobem zamiast ekranu (MK 13.12: „grafika z produkcji albo danego wyrobu […] duży znak X, stop”):
        siatka tego samego wyrobu w różnych tkaninach + duży czerwony X. Pełna od klatki 0 (= okładka), schodzi na `until`."""
        out = self.clock.at(el["until"])
        top, h = el.get("top", 118), el.get("height", 767)
        cols, rows = el.get("cols", 9), el.get("rows", 6)
        fabrics = el.get("fabrics", ["#CDB79E", "#3E4A57", "#2F4B6E", "#6F8FAF", "#C9A15B", "#7C8A55", "#4E7A5E", "#D9D4CC", "#EFE6D6", "#A8453F"])
        cell, gap = el.get("cell", 96), 14
        x0 = (W - (cols * cell + (cols - 1) * gap)) / 2
        y0 = (h - (rows * cell + (rows - 1) * gap)) / 2
        pid = self.uid("pc")
        tiles = "".join(f'<i class="pc-t" style="left:{x0 + c * (cell + gap)}px;top:{y0 + r * (cell + gap)}px;width:{cell}px;height:{cell}px;'
                        f'background-color:{fabrics[(r * 3 + c * 7) % len(fabrics)]}"></i>' for r in range(rows) for c in range(cols))
        self.html.append(f'<div class="pcov" id="{pid}" style="top:{top}px;height:{h}px">{tiles}'
                         f'<b class="pc-x pc-x1"></b><b class="pc-x pc-x2"></b></div>')
        self.js.append(f'tl.set("#{pid}",{{opacity:1}},0);'
                       f'tl.fromTo("#{pid} .pc-x",{{scale:1}},{{scale:1.08,duration:.18,yoyo:true,repeat:1,ease:"power2.out"}},{el.get("pulse_at", 0.9)});'
                       f'tl.to("#{pid}",{{yPercent:-100,duration:.45,ease:"power3.in"}},{out - .45});')
        self.cue(out - .45, "whoosh-2.mp3", -20)

    def context_card(self, el):
        """Okładka + pierwsze sekundy rolki technicznej (MK 13.12: „nie wiadomo, od czego zaczynam, jaki jest problem”):
        na szwie zamiast nagłówka bazy — BRANŻA (kto) + PROBLEM jako pytanie, na które rolka odpowiada. Widoczna od
        klatki 0, więc to ona jest okładką; schodzi na słowie `until`, odsłaniając panel bazy."""
        out = self.clock.at(el["until"])
        top, h = el.get("top", 885), el.get("height", 285)
        cid = self.uid("cx")
        self.html.append(f'<div class="ctx" id="{cid}" style="top:{top}px;height:{h}px">'
                         f'<div class="ctx-tag">{icon(el.get("icon", "factory"), 34, PAL["accent"], 2.2)}<span>{html.escape(el["who"])}</span></div>'
                         f'<div class="ctx-lead">{html.escape(el["lead"])}</div><div class="ctx-main">{html.escape(el["main"])}</div></div>')
        self.js.append(f'tl.set("#{cid}",{{opacity:1}},0);'
                       f'tl.fromTo("#{cid} .ctx-main",{{scale:1}},{{scale:1.06,duration:.35,yoyo:true,repeat:1,ease:"sine.inOut"}},{el.get("pulse_at", 0.6)});'
                       f'tl.to("#{cid}",{{opacity:0,y:40,duration:.3,ease:"power2.in"}},{out - .3});')
        self.cue(out - .3, "whoosh-2.mp3", -22)

    def migrate(self, el):
        """Plansza „migracja danych” nad oknem twarzy: wiersze lecą ze starej bazy do nowej struktury (styl D).
        Przykrywa serię skoków obrazu w gotowym pliku (B3 G) — dlatego kryje twarz, a kończy się nad napisami."""
        t0, out = self.clock.at(el["at"]), self.clock.at(el["until"])
        top, h = el.get("top", 0), el.get("height", 1030)
        mid = self.uid("mg")
        rows = "".join(f'<i class="mg-row" style="top:{h / 2 - 70 + (k % 3) * 46}px"></i>' for k in range(6))
        self.html.append(f'<div class="mgr" id="{mid}" style="top:{top}px;height:{h}px">'
                         f'<div class="mg-ic mg-a">{icon("database", 170, PAL["accent"], 1.8)}</div>'
                         f'<div class="mg-ic mg-b">{icon("layers", 170, PAL["accent"], 1.8)}</div>{rows}</div>')
        self.cue(t0, "whoosh-2.mp3", -19)
        self.cue(out - .35, "sukces-2.mp3", -21)
        self.js.append(f'tl.fromTo("#{mid}",{{opacity:0}},{{opacity:1,duration:.18}},{t0 - .05});'
                       f'tl.fromTo("#{mid} .mg-a",{{x:-60,opacity:0}},{{x:0,opacity:1,duration:.3,ease:"power3.out"}},{t0});'
                       f'tl.fromTo("#{mid} .mg-b",{{x:60,opacity:0}},{{x:0,opacity:1,duration:.3,ease:"power3.out"}},{t0 + .12});'
                       f'tl.fromTo("#{mid} .mg-row",{{left:250,opacity:0,scaleX:.4}},'
                       f'{{left:690,opacity:1,scaleX:1,duration:.55,ease:"power2.inOut",stagger:{{each:.28,repeat:1,yoyo:false}}}},{t0 + .3});'
                       f'tl.to("#{mid} .mg-b",{{scale:1.12,duration:.18,yoyo:true,repeat:1}},{out - .4});'
                       f'tl.to("#{mid}",{{opacity:0,duration:.2}},{out - .2});')

    def cover(self, top, t_in, t_out):
        """Zasłona dolnego panelu gotowej rolki pod oknem — inaczej spod okna wystają litery planszy (MK 13.12 kontrola)."""
        cid = self.uid("cv")
        self.html.append(f'<div class="cover" id="{cid}" style="top:{top - 34}px"></div>')
        self.js.append(f'tl.fromTo("#{cid}",{{opacity:0}},{{opacity:1,duration:.25}},{t_in - .05});'
                       f'tl.to("#{cid}",{{opacity:0,duration:.25}},{t_out - .2});')

    def form_fill(self, el):
        """Okno systemu, w którym pola wypełniają się na słowach, palec klika przycisk, wychodzi wynik."""
        top, out = el["top"], self.clock.at(el["until"])
        wid = self.uid("ff")
        rows = el["rows"]
        body = "".join(f'<div class="pw-row"><b>{html.escape(r[0])}</b><span class="ff-v" id="{wid}-v{i}">{html.escape(r[1])}</span></div>'
                       for i, r in enumerate(rows))
        extra = ""
        if el.get("button"):   # przycisk w pasku okna — okno mieści się między napisami a strefą Reels (y ≤ 1660)
            extra += (f'<div class="ff-btn" id="{wid}-b">{html.escape(el["button"]["text"])}</div>'
                      f'<div class="tap" id="{wid}-tap" style="left:820px;top:33px"></div>'
                      f'<div class="finger" id="{wid}-f" style="left:800px;top:40px">{icon("pointer", 96, "#0E1F1A", 1.8)}</div>')
        if el.get("result"):
            extra += (f'<div class="hour" id="{wid}-r">{icon(el["result"].get("icon", "clock"), 40, PAL["on_accent"], 2.6)}'
                      f'<span>{html.escape(el["result"]["text"])}</span></div>')
        self.html.append(f'<div class="pwin compact" id="{wid}" style="top:{top}px;background:{PAL["mockup"]["panel"]}">'
                         f'<div class="pw-bar"><i></i><i></i><i></i><span>{html.escape(el["title"])}</span></div>'
                         f'<div class="pw-body">{body}</div>{extra}</div>')
        t0 = self.clock.at(el["enter_at"])
        self.cover(top, t0, out)
        self.cue(t0, "whoosh-2.mp3", -21)
        self.js.append(f'tl.fromTo("#{wid}",{{opacity:0,y:160,scale:.92}},{{opacity:1,y:0,scale:1,duration:.45,ease:"back.out(1.4)"}},{t0});')
        for i, r in enumerate(rows):
            t = self.clock.at(r[2]) if len(r) > 2 and r[2] is not None else t0 + .2
            if len(r) > 2 and r[2] is not None:
                self.cue(t, "klik-2.mp3", -24)
            self.js.append(f'tl.fromTo("#{wid}-v{i}",{{clipPath:"inset(0% 100% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:.35,ease:"steps(8)"}},{t});'
                           f'tl.fromTo("#{wid}-v{i}",{{backgroundColor:"rgba(47,211,160,.35)"}},{{backgroundColor:"rgba(47,211,160,0)",duration:.6}},{t + .35});')
        if el.get("button"):
            tc = self.clock.at(el["button"]["at"])
            self.cue(tc, "klik-2.mp3", -14)
            self.js.append(f'tl.fromTo("#{wid}-b",{{opacity:0}},{{opacity:1,duration:.25}},{t0 + .3});'
                           f'tl.fromTo("#{wid}-f",{{opacity:0,x:260,y:200}},{{opacity:1,x:0,y:0,duration:.45,ease:"power2.out"}},{tc - .45});'
                           f'tl.fromTo("#{wid}-tap",{{opacity:.9,scale:.2}},{{opacity:0,scale:2.4,duration:.5,ease:"power2.out"}},{tc});'
                           f'tl.to("#{wid}-f",{{scale:.85,duration:.08,yoyo:true,repeat:1}},{tc});'
                           f'tl.to("#{wid}-b",{{scale:.94,duration:.08,yoyo:true,repeat:1}},{tc});'
                           f'tl.to("#{wid}-f",{{opacity:0,duration:.25}},{tc + .6});')
        if el.get("result"):
            tr = self.clock.at(el["result"]["at"])
            self.cue(tr, "sukces-2.mp3", -19)
            self.js.append(f'tl.fromTo("#{wid}-r",{{opacity:0,scale:.3,rotation:20}},{{opacity:1,scale:1,rotation:0,duration:.35,ease:"back.out(2.5)"}},{tr});')
        self.js.append(f'tl.to("#{wid}",{{opacity:0,y:80,duration:.3,ease:"power2.in"}},{out - .3});')

    def pdf_counter(self, el):
        """Plik PDF rośnie stronami (licznik 1→N), potem drukarka wysuwa etykietę z kodem i etykieta ląduje na paczce."""
        top, out = el["top"], self.clock.at(el["until"])
        t0, tn = self.clock.at(el["at"]), self.clock.at(el["count_at"])
        pid, cid = self.uid("pdf"), self.uid("cnt")
        pages = "".join(f'<div class="pp" style="transform:translate({i * 14}px,{-i * 14}px)"><em>PDF</em>'
                        + "".join('<s></s>' for _ in range(5)) + '<u></u></div>' for i in range(5, -1, -1))
        bars = "".join(f'<i style="width:{w}px"></i>' for w in (4, 2, 6, 2, 3, 5, 2, 4, 6, 2, 3, 2, 5, 4, 2, 6, 3))
        self.html.append(f'<div class="pdfbox" id="{pid}" style="top:{top}px"><div class="pstack">{pages}</div>'
                         f'<div class="pcount"><b id="{cid}">1</b><span>{html.escape(el.get("unit", "stron"))}</span></div>'
                         f'<div class="printer" id="{pid}-pr">{icon("printer", 110, "#fff", 1.6)}</div>'
                         f'<div class="lbl" id="{pid}-l"><div class="bars">{bars}</div><small>{html.escape(el.get("code", "ZAM 0142 · 1/40"))}</small></div>'
                         f'<div class="parcel" id="{pid}-box"></div></div>')
        self.cue(t0, "whoosh-2.mp3", -21)
        self.cue(t0 + .35, "licznik-3.mp3", -23)
        self.cue(tn, "pop-1.mp3", -17)
        self.js.append(f'tl.fromTo("#{pid}",{{opacity:0,y:140}},{{opacity:1,y:0,duration:.4,ease:"back.out(1.5)"}},{t0});'
                       f'tl.fromTo("#{pid} .pp",{{opacity:0,y:60}},{{opacity:1,y:0,duration:.25,stagger:{max(.08, (tn - t0 - .4) / 6):.2f}}},{t0 + .15});'
                       f'var c{cid}={{v:1}};tl.to(c{cid},{{v:{el.get("to", 40)},duration:{max(.4, tn - t0 - .3):.2f},ease:"power1.in",'
                       f'onUpdate:function(){{document.getElementById("{cid}").textContent=Math.round(c{cid}.v)}}}},{t0 + .3});'
                       f'tl.fromTo("#{pid} .pcount",{{scale:1}},{{scale:1.25,duration:.12,yoyo:true,repeat:1}},{tn});')
        if el.get("print_at"):
            tp = self.clock.at(el["print_at"])
            self.cue(tp, "przycisk-2.mp3", -19)
            self.js.append(f'tl.fromTo("#{pid}-pr",{{opacity:0,x:200}},{{opacity:1,x:0,duration:.35,ease:"power3.out"}},{tp - .3});'
                           f'tl.fromTo("#{pid}-l",{{opacity:0,y:-60,clipPath:"inset(0% 0% 100% 0%)"}},{{opacity:1,y:0,clipPath:"inset(0% 0% 0% 0%)",duration:.6,ease:"power1.out"}},{tp});')
        if el.get("stick_at"):
            ts = self.clock.at(el["stick_at"])
            self.cue(ts, "klik-2.mp3", -15)
            self.js.append(f'tl.fromTo("#{pid}-box",{{opacity:0,y:80}},{{opacity:1,y:0,duration:.3,ease:"back.out(1.6)"}},{ts - .35});'
                           f'tl.to("#{pid}-l",{{x:{el.get("stick_dx", 0)},y:{el.get("stick_dy", 230)},rotation:-4,scale:.86,duration:.22,ease:"power3.in"}},{ts - .1});'
                           f'tl.to("#{pid}-box",{{scale:.95,duration:.08,yoyo:true,repeat:1}},{ts + .12});')
        self.js.append(f'tl.to("#{pid}",{{opacity:0,y:80,duration:.3,ease:"power2.in"}},{out - .3});')

    def icon_pops(self, el):
        """Ikony z podpisem obok głowy (styl A), opcjonalnie przekreślone na słowie."""
        out = self.clock.at(el["until"])
        for it in el["items"]:
            iid, t = self.uid("ip"), self.clock.at(it["at"])
            glyph = logo_svg(it["logo"], it.get("color", "#fff")) if it.get("logo") else icon(it["icon"], it.get("size", 86), PAL["accent"], 2.2)
            label = f'<span>{html.escape(it["label"])}</span>' if it.get("label") else ""
            strike = '<i class="ip-x"></i>' if it.get("strike_at") else ""
            self.html.append(f'<div class="ipop" id="{iid}" style="left:{it["x"]}px;top:{it["y"]}px">{glyph}{label}{strike}</div>')
            self.cue(t, it.get("sfx", "pop-1.mp3"), it.get("peak", -20))
            self.js.append(f'tl.fromTo("#{iid}",{{opacity:0,scale:.3,y:40,rotation:{it.get("rot", 8)}}},'
                           f'{{opacity:1,scale:1,y:0,rotation:0,duration:.42,ease:"back.out(2.2)"}},{t});'
                           f'tl.to("#{iid}",{{y:-10,duration:1,ease:"sine.inOut",yoyo:true,repeat:1}},{t + .42});')
            if it.get("strike_at"):
                tx = self.clock.at(it["strike_at"])
                self.cue(tx, "glitch-4.mp3", -19)
                self.js.append(f'tl.fromTo("#{iid} .ip-x",{{scaleX:0}},{{scaleX:1,duration:.22,ease:"power3.out"}},{tx});'
                               f'tl.to("#{iid}",{{opacity:.55,duration:.2}},{tx + .2});')
            end = self.clock.at(it["until"]) if it.get("until") else out
            self.js.append(f'tl.to("#{iid}",{{opacity:0,scale:.6,y:-50,duration:.3,ease:"power2.in"}},{end - .3});')

    def slots(self, el):
        """Rząd pól formularza, który rośnie na słowach (3 → 6)."""
        y, out = el["y"], self.clock.at(el["until"])
        n_max = max(s["n"] for s in el["steps"])
        w, gap = el.get("w", 130), el.get("gap", 16)
        x0 = (W - (n_max * w + (n_max - 1) * gap)) / 2
        sid = self.uid("sl")
        boxes = "".join(f'<div class="fslot" id="{sid}-{k}" style="left:{x0 + k * (w + gap)}px;width:{w}px"><i></i><span>Pole {k + 1}</span></div>'
                        for k in range(n_max))
        self.html.append(f'<div class="fslots" id="{sid}" style="top:{y}px">{boxes}</div>')
        shown = 0
        for st in el["steps"]:
            t = self.clock.at(st["at"])
            self.cue(t, "pop-1.mp3", -19)
            for k in range(shown, st["n"]):
                self.js.append(f'tl.fromTo("#{sid}-{k}",{{opacity:0,scale:.3,y:30}},{{opacity:1,scale:1,y:0,duration:.3,ease:"back.out(2.6)"}},{t + (k - shown) * .07:.3f});')
            if shown:
                self.js.append(f'tl.fromTo("#{sid} .fslot",{{boxShadow:"0 0 0 0 rgba(0,0,0,0)"}},{{boxShadow:"0 0 30px {PAL["accent_glow"]}",duration:.25,yoyo:true,repeat:1}},{t + .2});')
            shown = st["n"]
        self.js.append(f'tl.to("#{sid} .fslot",{{opacity:0,y:30,duration:.25,stagger:.02,ease:"power2.in"}},{out - .35});')

    def overload(self, el):
        """Okno formularza, w którym pola mnożą się (N0→N1), na „pogubić” wszystko drga, jedno pole zostaje „nigdy nie użyte”."""
        top, out = el["top"], self.clock.at(el["until"])
        t0, tg = self.clock.at(el["at"]), self.clock.at(el["grow_until"])
        n0, n1 = el.get("from", 6), el.get("to", 24)
        oid, cid = self.uid("ov"), self.uid("cnt")
        chips = "".join(f'<div class="chip c{k}"><i></i><s></s></div>' for k in range(n1))
        cols = el.get("cols", 6)
        self.html.append(f'<div class="pwin" id="{oid}" style="top:{top}px;background:{PAL["mockup"]["panel"]}">'
                         f'<div class="pw-bar"><i></i><i></i><i></i><span>{html.escape(el["title"])}</span>'
                         f'<em class="pw-ver">pola: <b id="{cid}">{n0}</b></em></div><div class="ovgrid" style="grid-template-columns:repeat({cols},1fr)">{chips}</div>'
                         f'<div class="stamp unused" id="{oid}-x">{html.escape(el.get("unused_label", "nigdy nie użyte"))}</div></div>')
        self.cover(top, t0, out)
        self.cue(t0, "przycisk-2.mp3", -20)
        self.cue(t0 + .4, "narastanie-1.mp3", -24)
        step = max(.03, (tg - t0 - .3) / max(1, n1 - n0))
        self.js.append(f'tl.fromTo("#{oid}",{{opacity:0,y:160,scale:.92}},{{opacity:1,y:0,scale:1,duration:.45,ease:"back.out(1.4)"}},{t0});'
                       f'tl.set("#{oid} .chip",{{opacity:0}},0);'
                       + "".join(f'tl.set("#{oid} .c{k}",{{opacity:1}},{t0 + .1});' for k in range(n0))
                       + f'tl.to("#{oid} .chip:nth-child(n+{n0 + 1})",{{opacity:1,duration:.12,stagger:{step:.3f}}},{t0 + .3});'
                       f'var c{cid}={{v:{n0}}};tl.to(c{cid},{{v:{n1},duration:{step * (n1 - n0):.2f},ease:"none",'
                       f'onUpdate:function(){{document.getElementById("{cid}").textContent=Math.round(c{cid}.v)}}}},{t0 + .3});')
        if el.get("glitch_at"):
            tgl = self.clock.at(el["glitch_at"])
            self.cue(tgl, "glitch-4.mp3", -17)
            self.js.append(f'tl.to("#{oid}",{{x:-14,duration:.05,yoyo:true,repeat:5,ease:"none"}},{tgl});'
                           f'tl.to("#{oid} .chip",{{backgroundColor:"#F9D7DC",duration:.15}},{tgl});'
                           f'tl.to("#{oid} .chip",{{backgroundColor:"#EEF4F1",duration:.3}},{tgl + .5});')
        if el.get("unused_at"):
            tu = self.clock.at(el["unused_at"])
            k = el.get("unused_index", n1 - 3)
            self.cue(tu, "uderzenie-4.mp3", -19)
            self.js.append(f'tl.to("#{oid} .chip:not(.c{k})",{{opacity:.35,duration:.25}},{tu});'
                           f'tl.to("#{oid} .c{k}",{{scale:1.25,boxShadow:"inset 0 0 0 4px #E0475B",duration:.25,ease:"back.out(2)"}},{tu});'
                           f'tl.fromTo("#{oid}-x",{{opacity:0,scale:2.4,rotation:-18}},{{opacity:1,scale:1,rotation:-8,duration:.25,ease:"power4.out"}},{tu + .15});')
        self.js.append(f'tl.to("#{oid}",{{opacity:0,y:80,duration:.3,ease:"power2.in"}},{out - .3});')

    # ── 14.12 (MK: „wideo poprawiaj pod kątem animacji i dynamiki, razem z dźwiękiem”) ──
    def slam(self, el):
        """Uderzenie słowem: 2–4 słowa/liczba wjeżdżają dużym napisem z drgnięciem kadru i dźwiękiem uderzenia.
        Na najmocniejszych słowach (liczba, puenta) — 3–5 na rolkę, nie więcej, bo przestaje działać."""
        for it in el["items"]:
            sid, t = self.uid("sl"), self.clock.at(it["at"])
            end = self.clock.at(it["until"]) if it.get("until") else t + it.get("hold", 1.4)
            cls = "slam alt" if it.get("alt") else "slam"
            self.html.append(f'<div class="{cls}" id="{sid}" style="top:{it.get("y", 560)}px;font-size:{it.get("size", 120)}px">'
                             f'{html.escape(it["text"])}</div>')
            self.cue(t - .02, it.get("sfx", "uderzenie-4.mp3"), it.get("peak", -16))
            self.js.append(f'tl.fromTo("#{sid}",{{opacity:0,scale:2.1,rotation:{it.get("rot", -4)}}},'
                           f'{{opacity:1,scale:1,rotation:{it.get("rot", -4) / 2},duration:.18,ease:"power4.in"}},{t});'
                           f'tl.fromTo("#root",{{x:0,y:0}},{{x:"random(-14,14)",y:"random(-10,10)",duration:.04,repeat:5,yoyo:true,'
                           f'ease:"none",clearProps:"x,y"}},{t + .17});'
                           f'tl.to("#{sid}",{{scale:1.06,duration:{max(.3, end - t - .5):.2f},ease:"sine.out"}},{t + .2});'
                           f'tl.to("#{sid}",{{opacity:0,scale:.85,y:-40,duration:.22,ease:"power2.in"}},{end - .22});')

    def punch(self, el):
        """Akcentowe przybliżenie całego kadru na słowie (puenta, liczba) — inne niż skoki planu na sklejkach bazy:
        szybki wjazd 0,12 s, trzymanie, łagodny powrót. origin = miejsce twarzy (w układzie split twarz jest na dole)."""
        for it in el["items"]:
            t = self.clock.at(it["at"])
            hold = (self.clock.at(it["until"]) - t) if it.get("until") else it.get("hold", 1.2)
            self.beats.append(t)
            self.js.append(f'tl.to("#base",{{scale:{it.get("scale", 1.18)},transformOrigin:"{it.get("origin", "50% 72%")}",'
                           f'duration:.12,ease:"power3.out"}},{t});'
                           f'tl.to("#base",{{scale:1,duration:.35,ease:"power2.inOut"}},{t + hold});')
            if it.get("sfx"):
                self.cue(t, it["sfx"], it.get("peak", -20))

    def payoff(self, el):
        """Dźwięk puenty: narastanie, które kończy się w klatce puenty, i akord na niej (opcjonalnie błysk)."""
        t = self.clock.at(el["at"])
        self.cue(t - el.get("lead", 1.3), el.get("riser", "narastanie-1.mp3"), el.get("riser_peak", -24))
        self.cue(t, el.get("hit", "puenta-4.mp3"), el.get("peak", -17))
        if el.get("flash", True):
            fid = self.uid("fl")
            self.html.append(f'<div class="flash" id="{fid}"></div>')
            self.js.append(f'tl.fromTo("#{fid}",{{opacity:.55}},{{opacity:0,duration:.35,ease:"power2.out"}},{t});')

    def rhythm_report(self, splices, limit=5.0):
        """Kontrola rytmu: odcinki dłuższe niż `limit` s, w których nie dzieje się nic (efekt, przybliżenie, sklejka bazy)."""
        marks = sorted({0.0, self.dur, *[t for t, _, _ in self.sfx], *self.beats, *splices})
        return [(round(a, 2), round(b, 2)) for a, b in zip(marks, marks[1:]) if b - a > limit]

    def sound(self, el):
        """Same efekty pod animacje, które już są w gotowym pliku (plansze, makiety) — w klatce ich pojawienia się."""
        for it in el["items"]:
            self.cue(self.clock.at(it["at"]), it["file"], it.get("peak", -20))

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
.ff-v{{display:inline-block;padding:2px 8px;border-radius:8px;font-weight:700}}
.ff-btn{{position:absolute;right:18px;top:9px;height:48px;padding:0 22px;border-radius:14px;background:{p['accent']};color:{p['on_accent']};font-size:25px;font-weight:900;
  display:flex;align-items:center;justify-content:center;opacity:0;z-index:5}}
.compact .pw-row{{height:62px;font-size:27px}} .compact .pw-body{{padding:10px 22px 14px}} .compact .pw-row b{{width:220px}}
.pdfbox{{position:absolute;left:70px;width:940px;height:390px;border-radius:26px;background:#0B231C;box-shadow:0 24px 60px rgba(0,0,0,.55),0 0 0 3px {p['accent']};z-index:4;opacity:0}}
.pstack{{position:absolute;left:100px;top:76px;width:240px;height:286px}}
.pp{{position:absolute;inset:0;border-radius:16px;background:#fff;box-shadow:0 10px 30px rgba(0,0,0,.4);padding:60px 28px 0;opacity:0}}
.pp em{{position:absolute;left:24px;top:18px;font-style:normal;font-weight:900;font-size:24px;color:#fff;background:#E0475B;border-radius:8px;padding:2px 12px}}
.pp s{{display:block;height:12px;margin-bottom:20px;border-radius:6px;background:#D3DED9;text-decoration:none}}
.pp u{{position:absolute;left:28px;right:28px;bottom:26px;height:64px;border-radius:8px;
  background:repeating-linear-gradient(90deg,#0E1F1A 0 4px,#fff 4px 7px,#0E1F1A 7px 9px,#fff 9px 14px)}}
.pcount{{position:absolute;left:0;top:6px;width:450px;text-align:center;color:#fff;font-weight:900;transform-origin:center}}
.pcount b{{font-size:58px;color:{p['accent']};font-variant-numeric:tabular-nums;text-shadow:0 0 30px {p['accent_glow']}}}
.pcount span{{font-size:36px;margin-left:12px}}
.printer{{position:absolute;left:600px;top:18px;width:200px;height:150px;border-radius:30px;background:rgba(7,27,21,.92);border:3px solid {p['accent']};
  display:flex;align-items:center;justify-content:center;opacity:0}}
.lbl{{position:absolute;left:570px;top:160px;width:260px;height:116px;border-radius:12px;background:#fff;padding:18px 20px;opacity:0;box-shadow:0 10px 24px rgba(0,0,0,.4);z-index:6}}
.lbl .bars{{display:flex;gap:4px;height:58px}} .lbl .bars i{{display:block;background:#0E1F1A;height:100%}}
.lbl small{{display:block;margin-top:10px;font-size:20px;font-weight:800;color:#0E1F1A;letter-spacing:.06em}}
.parcel{{position:absolute;left:530px;top:290px;width:340px;height:96px;border-radius:14px;background:#C89A62;opacity:0;
  box-shadow:inset 0 -14px 0 rgba(0,0,0,.12),0 10px 24px rgba(0,0,0,.4)}}
.slam{{position:absolute;left:0;right:0;z-index:7;opacity:0;text-align:center;font-weight:900;letter-spacing:-2px;word-spacing:28px;line-height:1;
  color:#fff;text-transform:uppercase;-webkit-text-stroke:4px #071B15;paint-order:stroke fill;text-shadow:0 10px 0 #071B15,0 0 60px {p['accent_glow']}}}
.slam.alt{{color:{p['accent']}}}
.flash{{position:absolute;inset:0;z-index:8;opacity:0;background:#fff;pointer-events:none}}
.ipop{{position:absolute;z-index:5;opacity:0;display:flex;flex-direction:column;align-items:center;gap:10px;padding:22px 22px 16px;border-radius:30px;
  background:rgba(7,27,21,.9);border:3px solid {p['accent']};box-shadow:0 0 34px {p['accent_glow']};color:#fff;font-weight:800;font-size:30px;text-align:center}}
.ipop svg{{display:block}}
.ip-x{{position:absolute;left:-10px;right:-10px;top:50%;height:12px;margin-top:-6px;border-radius:6px;background:#E0475B;transform:rotate(-24deg) scaleX(0);transform-origin:left}}
.fslots{{position:absolute;left:0;right:0;height:110px;z-index:4}}
.fslot{{position:absolute;top:0;height:104px;border-radius:18px;background:#fff;opacity:0;padding:14px 14px 0;box-shadow:0 10px 26px rgba(0,0,0,.4)}}
.fslot i{{display:block;height:34px;border-radius:8px;border:3px solid #C9D6D0}}
.fslot span{{display:block;margin-top:10px;font-size:22px;font-weight:800;color:#14795E}}
.ovgrid{{display:grid;gap:10px;padding:16px 22px 22px}}
.chip{{height:58px;border-radius:12px;background:#EEF4F1;padding:10px 12px}}
.chip i{{display:block;width:60%;height:10px;border-radius:5px;background:#9FB4AB;margin-bottom:8px}}
.chip s{{display:block;height:14px;border-radius:5px;border:2px solid #C9D6D0;text-decoration:none}}
.stamp.unused{{left:auto;right:30px;bottom:-34px;font-size:40px}}
.coverimg{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;z-index:9;opacity:0;object-fit:cover}}
.pcov{{position:absolute;left:0;right:0;z-index:4;opacity:0;background:#071B15;overflow:hidden}}
.pc-t{{position:absolute;border-radius:38% 42% 40% 44%;background-image:radial-gradient(circle at 34% 28%,rgba(255,255,255,.34),rgba(255,255,255,0) 58%),radial-gradient(circle at 70% 80%,rgba(0,0,0,.28),rgba(0,0,0,0) 60%);box-shadow:inset 0 -6px 10px rgba(0,0,0,.25),0 8px 16px rgba(0,0,0,.4)}}
.pc-t::after{{content:"";position:absolute;left:50%;top:50%;width:12px;height:12px;margin:-6px;border-radius:50%;background:rgba(0,0,0,.28)}}
.pc-x{{position:absolute;left:50%;top:50%;width:1000px;height:96px;margin:-48px 0 0 -500px;border-radius:48px;background:#E5484D;box-shadow:0 0 0 10px #071B15,0 18px 40px rgba(0,0,0,.5)}}
.pc-x1{{transform:rotate(36deg)}} .pc-x2{{transform:rotate(-36deg)}}
.ctx{{position:absolute;left:0;right:0;z-index:4;opacity:0;background:#071B15;padding:22px 44px 0;box-sizing:border-box}}
.ctx-tag{{display:flex;align-items:center;gap:12px;font:700 30px/1 "Space Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:{PAL["accent"]}}}
.ctx-lead{{margin-top:18px;font:700 50px/1.1 "Plus Jakarta Sans",sans-serif;color:#fff}}
.ctx-main{{margin-top:6px;font:800 118px/1.05 "Plus Jakarta Sans",sans-serif;color:{PAL["accent"]};transform-origin:left center;letter-spacing:-.02em}}
.mgr{{position:absolute;left:0;right:0;z-index:4;opacity:0;background:#071B15;border-bottom:4px solid {PAL["accent"]}}}
.mg-ic{{position:absolute;top:calc(50% - 125px);width:250px;height:250px;border-radius:44px;background:#0B231C;border:3px solid {PAL["accent"]};display:flex;align-items:center;justify-content:center}}
.mg-a{{left:60px}} .mg-b{{right:60px}}
.mg-row{{position:absolute;left:250px;width:140px;height:30px;border-radius:10px;background:{PAL["accent"]};opacity:0;transform-origin:left center}}
.cover{{position:absolute;left:0;right:0;height:450px;z-index:3;opacity:0;background:#071B15}}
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


def sound_plan(spec, sample):
    """Efekty + warstwy dźwięku (jingiel/intro). Warstwa jest wymienna: zmiana pliku = `--reuse`, bez renderu obrazu."""
    plan = sorted(sample.sfx)
    layers = list(spec.get("sound_layers", []))
    if spec.get("jingle"):
        layers.append(spec["jingle"])
    for layer in layers:
        # jingiel/intro to muzyka → allowlista Content ID (18.12); efekty z elementów (assets/sfx) nie
        plan.append((sample.clock.at(layer["at"]), str(require_licensed_music(PROJECT / layer["file"])), layer.get("peak", -12)))
    return plan


def mux(video, audio_src, out, limiter=True):
    """Obraz z renderu + dźwięk; limiter −1,5 dBTP, bo efekty i intro dokładamy do już znormalizowanego miksu."""
    af = ["-af", "alimiter=limit=0.84:attack=1:release=60:level=false"] if limiter else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio_src), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", *af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", str(out)],
                   check=True)


def render_full(spec, snapshot=None, reuse=False):
    """Cała rolka (partie od 13.12): gotowy plik <clip>__reels-F.mp4 + warstwa ruchu → final/samples/<variant>__reels-F.mp4.

    Głos, cięcia, plansze i muzyka są 1:1 z oryginału (B1 krawędzie się nie zmieniają); dochodzą obraz i efekty.
    Zapis przez plik tymczasowy i podmianę jednym ruchem (WYTYCZNE: render nadpisujący plik podlinkowany w Studiu).
    """
    clip, variant = spec["clip"], spec["variant"]
    # 14.12: zajawka 4:5 (`"format": "feed"`, baza z pola `base`) — ta sama warstwa ruchu na kadrze 1080×1350
    global H
    fmt = spec.get("format", "reels")
    H = {"reels": 1920, "feed": 1350}[fmt]
    base_name = spec.get("base", f"{clip}__{fmt}-F.mp4")
    # 14.12: baza zrobiona w tym worktree (np. rolka organiczna z reklamy) ma pierwszeństwo przed kopią w Studiu
    local = PROJECT / "final" / "samples" / base_name
    src = local if local.exists() else FINALS / base_name
    dur = round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      str(src)], capture_output=True, text=True).stdout), 3)
    folder = BUILD / "motion" / variant
    for sub in ("media", "vendor", "fonts"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    shutil.copy(GSAP, folder / "vendor" / "gsap.min.js")
    for font in [*(BRAND / "fonts").glob("*.woff2"), *(BRAND / "fonts").glob("*.ttf")]:
        shutil.copy(font, folder / "fonts" / font.name)
    base = folder / "media" / "base.mp4"
    if not base.exists() or base.stat().st_mtime < src.stat().st_mtime:
        shutil.copy(src, base)
    sample = Sample(spec, Clock(reel_words(clip, src), 0.0, dur), dur)
    (folder / "index.html").write_text(sample.build())
    lib = LIBRARY / clip   # sklejki bazy (oś biblioteki; rolka z tempem 1,05× ma master-x1.05)
    tempo = 1.05 if (lib / "master-x1.05.mp4").exists() else 1.0
    splices = [t / tempo for t in json.load(open(lib / "splices.json"))] if (lib / "splices.json").exists() else []
    gaps = sample.rhythm_report(splices)
    print(f"   rytm: {'✓ nic nie stoi dłużej niż 5 s' if not gaps else '⚠ bez zmiany > 5 s: ' + ', '.join(f'{a}–{b}' for a, b in gaps)}")
    for media_name, path in sample.media.items():
        shutil.copy(path, folder / "media" / media_name)
    if snapshot is not None:
        r = hf(["snapshot", ".", "--at", ",".join(str(t) for t in snapshot)], folder)
        print(r.stdout[-1500:], r.stderr[-1500:])
        return None
    raw = folder / "render.mp4"
    if not (reuse and raw.exists()):
        raw.unlink(missing_ok=True)
        r = hf(["render", ".", "-o", str(raw), "--fps", str(FPS), "--quality", "high"], folder)
        if not raw.exists():
            raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    plan = sound_plan(spec, sample)
    wav = add_sfx(src, plan, folder / "mix-sfx.wav") if plan else src
    (folder / "sfx-plan.json").write_text(json.dumps(plan, indent=0))
    final_dir = PROJECT / "final" / "samples"
    final_dir.mkdir(parents=True, exist_ok=True)
    out = final_dir / f"{variant}__{fmt}-F.mp4"
    tmp = out.with_name(f".{out.name}.tmp.mp4")
    mux(raw, wav, tmp)
    os.replace(tmp, out)
    print(f"   {variant}: {len(plan)} efektów → {out}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out", help="katalog wyników (przed/po) — tylko próbki z `fragment`")
    ap.add_argument("--snapshot", nargs="*", type=float, help="tylko klatki kontrolne (sekundy osi próbki)")
    ap.add_argument("--reuse", action="store_true", help="obraz z poprzedniego renderu (build/…/render.mp4), tylko dźwięk od nowa")
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text())
    if "motion" in spec:   # storyboard wariantu z warstwą ruchu (package.py <wariant>)
        spec = dict(spec["motion"], clip=spec["clip"], variant=Path(a.spec).stem)
    if "fragment" not in spec:
        render_full(spec, a.snapshot, a.reuse)
        return
    if not a.out:
        raise SystemExit("próbka z `fragment` wymaga --out")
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
        plan.append((sample.clock.at(jingle["at"]), str(require_licensed_music(PROJECT / jingle["file"])), jingle.get("peak", -12)))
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
