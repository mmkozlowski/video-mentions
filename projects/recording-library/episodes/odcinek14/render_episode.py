"""Montaż dokładny odcinka 14 (faza 2): listy cięć + plan dodatków → gotowy odcinek z oprawą kanału.

Użycie:  python3 render_episode.py [AB|A] [--only-body]
Wynik:   out/odcinek14-<prio>.mp4, out/odcinek14-<prio>-chapters.txt, out/odcinek14-<prio>-parts.json

Kolejność (WYTYCZNE-MONTAZU + otwarcie-odcinka-uklad): „W tym odcinku” z muzyką → stopklatka z jinglem →
przedstawienie + „Dobra, wracamy do tematu” (gotowa wstawka kanału, wycięta z renderu odcinka o meblach, sam
plansze bez twarzy) → treść → zaproszenie na konsultację (ins-mid) → treść → CTA → „Subskrybuj” (własna plansza,
głos z ins-yt-sub bez „co czwartek”) → „Dziękuję i do zobaczenia” → plansza końcowa flowbiz.
"""
import json
import os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edl_odcinek14 as E
import episode14_plan as PL
from render_rough import CAM, SCREEN, OFFSET, words, snap

GFX = HERE / "graphics"
BROLL = Path.home() / "Repo/video-mentions/projects/recording-library/assets/broll"
SAMPLES = Path.home() / "Media/flowbiz-wideo/projects/recording-library/final/samples"
DORAM = SAMPLES / "ep-doram__youtube-F--with-inserts.mp4"
INS_MID = SAMPLES / "ins-mid__youtube-F.mp4"
INS_SUB = SAMPLES / "ins-yt-sub__youtube-F.mp4"
MUSIC_TEASER = Path.home() / "Repo/video-mentions/projects/recording-library/assets/music/tlo.mp3"
TEASER_LABEL = Path.home() / "Repo/video-mentions/projects/recording-library/packaging/overlays/teaser-label.png"
INTRO = (23.833, 55.833)        # przedstawienie + „Dobra, wracamy do tematu” w renderze odcinka o meblach (granice z luminancji)
STING_AUDIO = (22.2, 23.833)    # sam jingle (koniec fragmentów → start przedstawienia)
SUB_VOICE_END = 4.10            # „…zasubskrybuj ten kanał,” — bez „a nowy odcinek pojawia się co czwartek”
SUB_LEN = 5.0
ENDCARD = 2.5

GRADE = "eq=contrast=1.10:saturation=1.18:brightness=0.01,unsharp=5:5:0.3"
VOICE = ("highpass=f=80:poles=2,highpass=f=80:poles=2,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1:g=2.5,"
         "acompressor=threshold=-20dB:ratio=3:attack=5:release=80")
VID = "-c:v h264_videotoolbox -b:v 10M -maxrate 14M -pix_fmt yuv420p -r 30 -profile:v high".split()
AUD = "-c:a aac -b:a 192k -ar 48000 -ac 2".split()
ZOOMS = (1.04, 1.12)
FADE = 0.012
SPLIT_SHIFT = 230   # w układzie dzielonym kamera przesunięta w lewo (twarz ~x 730, panel od x 1170)


def run(cmd):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *cmd], capture_output=True, text=True)
    if r.returncode:
        print(" ".join(map(str, cmd))[:3000]); print(r.stderr[-3000:]); raise SystemExit(1)


def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout)


def clip(windows, s, e):
    """Okna z czasu źródła → względne do ujęcia [s, e)."""
    out = []
    for w in windows:
        a, b = max(w["a"], s), min(w["b"], e)
        if b - a > 0.05:
            moved = {"t0": round(w["t0"] + (a - w["a"]), 3)} if "t0" in w else {}   # 10.12: ekran ciągły przez cięcie
            out.append({**w, **moved, "a": round(a - s, 3), "b": round(b - s, 3)})
    return out


ZOOM_RAMP = 0.4


# wersja filtrów obrazu w kluczu cache ujęć — zmiana kodu filtra bez zmiany planu też ma przerenderować ujęcie (09.12:
# poprawka przybliżeń nie weszła, bo ujęcia wzięto z cache)
FILTER_VERSION = "zoom-z-2026-12-09"


def zoom_chain(zooms, layer_a):
    """Przybliżenie na element ekranu systemu (MK 09.12: „brakuje mi przybliżeń, jak pokazuję coś w systemie”):
    zoom(a, b, cx, cy, z) w czasie ujęcia, (cx, cy) w pikselach warstwy ekranu 1728×1080. Wjazd i wyjazd 0,4 s
    (smoothstep), między nimi trzymanie. T = czas ujęcia (czas wejścia warstwy + t)."""
    if not zooms:
        return ""
    ks, zsum, xsum, ysum = [], [], [], []
    for w in zooms:
        T = f"(t+{layer_a:.3f})"
        lin = f"min(clip(({T}-{w['a']:.3f})/{ZOOM_RAMP},0,1),clip(({w['b']:.3f}-{T})/{ZOOM_RAMP},0,1))"
        k = f"({lin}*{lin}*(3-2*{lin}))"
        zsum.append(f"{w['z'] - 1:.3f}*{k}")
        xsum.append(f"{w['cx'] - 864:.1f}*{k}")
        ysum.append(f"{w['cy'] - 540:.1f}*{k}")
    Z = "(1+" + "+".join(zsum) + ")"
    cx = "(864+" + "+".join(xsum) + ")"
    cy = "(540+" + "+".join(ysum) + ")"
    return (f",scale=w='2*trunc(864*{Z})':h='2*trunc(540*{Z})':eval=frame:flags=lanczos,"
            # 09.12: NIE iw/ih — crop bierze je z konfiguracji (1728×1080), więc clip(…,0,iw-1728) dawał zawsze 0 i każde
            # przybliżenie szło w lewy górny róg; pozycję liczymy z Z wprost
            f"crop=1728:1080:x='clip({cx}*{Z}-864,0,1728*{Z}-1728)':y='clip({cy}*{Z}-540,0,1080*{Z}-1080)'")


def shot(out, src, s, e, screen=None, extras=(), zoom=1.04, voice_fade=True):
    """Jedno ujęcie. screen=None | (name, st) — st = czas ekranu dla s."""
    d = e - s
    inputs = ["-ss", f"{s:.3f}", "-t", f"{d:.3f}", "-i", str(CAM[src])]
    ex = clip(extras, s, e)
    pngs = [w for w in ex if w["kind"] in ("png", "split")]
    brolls = [w for w in ex if w["kind"] == "broll"]
    cams = [w for w in ex if w["kind"] == "camera"]
    blurs = [w for w in ex if w["kind"] == "blur"]
    zooms = [w for w in ex if w["kind"] == "zoom"]
    cutaways = [w for w in ex if w["kind"] == "cutaway"]
    layers = []   # (input index, kind, window)
    # okna ekranu zsynchronizowanego = całe ujęcie minus okna „camera”
    screen_wins = []
    if screen:
        t, edges = 0.0, sorted((w["a"], w["b"]) for w in cams)
        for a, b in edges:
            if a - t > 0.05: screen_wins.append((t, a))
            t = max(t, b)
        if d - t > 0.05: screen_wins.append((t, d))
    n_in = 1
    for a, b in screen_wins:
        name, st = screen
        inputs += ["-ss", f"{max(st + a, 0):.3f}", "-t", f"{b - a:.3f}", "-i", str(SCREEN[name])]
        layers.append((n_in, "screen", dict(a=a, b=b, name=name, st=st + a))); n_in += 1
    for w in brolls:
        inputs += ["-ss", f"{w['t0']:.3f}", "-t", f"{w['b'] - w['a']:.3f}", "-i", str(SCREEN[w["screen"]])]
        layers.append((n_in, "screen", dict(a=w["a"], b=w["b"], name=w["screen"], st=w["t0"], pip=w.get("pip", True)))); n_in += 1
    for w in cutaways:
        path = BROLL / w["file"]
        if path.suffix.lower() in (".jpg", ".jpeg", ".png"):
            inputs += ["-loop", "1", "-t", f"{w['b'] - w['a']:.3f}", "-i", str(path)]
        else:
            inputs += ["-ss", f"{w['t0']:.3f}", "-t", f"{w['b'] - w['a']:.3f}", "-i", str(path)]
        layers.append((n_in, "cutaway", w)); n_in += 1
    for w in pngs:
        inputs += ["-loop", "1", "-t", f"{d:.3f}", "-i", str(GFX / f"{w['name']}.png")]
        layers.append((n_in, w["kind"], w)); n_in += 1

    n_cam = 1 + sum(1 for _, k, _ in layers if k in ("screen", "split"))
    f = [f"[0:v]scale=1920:1080:flags=lanczos,setsar=1,{GRADE},"
         f"crop=iw/{zoom}:ih/{zoom}:(iw-iw/{zoom})/2:(ih-ih/{zoom})/2,scale=1920:1080:flags=lanczos,fps=30,"
         f"split={n_cam}" + "".join(f"[c{i}]" for i in range(n_cam))]
    base, ci = "c0", 1
    for k, (idx, kind, w) in enumerate(layers):
        a, b = w["a"], w["b"]
        en = f"between(t,{a:.3f},{b:.3f})"
        if kind == "screen":
            chain = f"[{idx}:v]fps=30,scale=1728:1080:flags=lanczos,setsar=1" + zoom_chain(zooms, a)
            if w["name"] == "E2" and w["st"] < 62:     # baner „Cursorful udostępnia Twój ekran” (E2 do ~1:02)
                chain += f",drawbox=x=528:y=950:w=636:h=49:color=white:t=fill:enable='lt(t+{w['st']:.3f},62)'"
            if any(bw["a"] <= a + 0.01 and bw["b"] >= b - 0.01 for bw in blurs):
                chain += ",gblur=sigma=26"
            chain += f",pad=1920:1080:96:0:color=0x111111,setpts=PTS-STARTPTS+{a:.3f}/TB[s{k}]"
            f.append(chain)
            f.append(f"[c{ci}]scale=400:-2[p{k}]"); ci += 1
            if w.get("pip", True):
                f.append(f"[{base}][s{k}]overlay=0:0:enable='{en}':eof_action=pass[b{k}a]")
                f.append(f"[b{k}a][p{k}]overlay=W-w-24:H-h-24:enable='{en}'[b{k}]")
            else:
                f.append(f"[p{k}]nullsink")
                f.append(f"[{base}][s{k}]overlay=0:0:enable='{en}':eof_action=pass[b{k}]")
        elif kind == "cutaway":
            n = max(1, round((b - a) * 30))
            still = (BROLL / w["file"]).suffix.lower() in (".jpg", ".jpeg", ".png")
            move = (f",scale=3840:-2,zoompan=z='1+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30"
                    if still else ",fps=30")
            f.append(f"[{idx}:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080{move},setsar=1,"
                     f"format=rgba,fade=t=in:d=0.2:alpha=1,setpts=PTS-STARTPTS+{a:.3f}/TB[s{k}]")
            f.append(f"[{base}][s{k}]overlay=0:0:enable='{en}':eof_action=pass[b{k}]")
        elif kind == "split":
            f.append(f"[c{ci}]crop=1170:1080:{SPLIT_SHIFT}:0[x{k}]"); ci += 1
            f.append(f"[{base}][x{k}]overlay=0:0:enable='{en}'[b{k}a]")
            f.append(f"[{idx}:v]format=rgba[g{k}]")
            f.append(f"[b{k}a][g{k}]overlay=0:0:enable='{en}'[b{k}]")
        else:  # png
            fi, fo = a, max(a, b - 0.25)
            f.append(f"[{idx}:v]format=rgba,fade=t=in:st={fi:.3f}:d=0.25:alpha=1,fade=t=out:st={fo:.3f}:d=0.25:alpha=1[g{k}]")
            f.append(f"[{base}][g{k}]overlay=0:0:enable='{en}'[b{k}]")
        base = f"b{k}"
    f.append(f"[{base}]format=yuv420p[v]")
    af = VOICE + (f",afade=t=in:d={FADE},afade=t=out:st={d - FADE:.3f}:d={FADE}" if voice_fade else "")
    f.append(f"[0:a]{af}[a]")
    run([*inputs, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]", "-t", f"{d:.3f}", *VID, *AUD, str(out)])
    return d


def concat(parts, out):
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)])


def loudnorm(src, out, target=-14.0):
    """Dwa przebiegi, tryb liniowy (stały gain) — bez „pompowania”."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(src), "-af",
                        f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    gain = target - float(m["input_i"])
    tp = float(m["input_tp"]) + gain
    lim = ",alimiter=limit=0.84:level=false" if tp > -1.5 else ""   # −1,5 dBTP
    run(["-i", str(src), "-c:v", "copy", "-af", f"volume={gain:.2f}dB{lim}", *AUD, str(out)])
    return gain


def body_shots(prio, work):
    """Ujęcia treści w kolejności: [(path, block_id, dur)] + indeks końca części przed ins-mid."""
    cache, shots, mid_idx, k = {}, [], None, 0
    zoom_i = 0
    # 09.12 (MK: „tutaj są rozdziały i wstawki i to tak zawsze ma wyglądać” — ep-8-wdrozen): łącznik na pełny ekran
    # przed KAŻDYM rozdziałem; rozdział w opisie YouTube startuje NA łączniku
    import episode14_connectors as CONN
    connectors = CONN.build_all()
    for blk in E.BLOCKS:
        if blk["prio"] not in prio:
            continue
        if blk["id"] in connectors:
            cp = connectors[blk["id"]]
            shots.append((cp, "conn-" + blk["id"], dur(cp)))
        ws = cache.setdefault(blk["src"], words(blk["src"]))
        scr = blk["screen"]; cursor = scr[1] if isinstance(scr, tuple) else None
        extras = PL.EXTRAS.get(blk["id"], [])
        for i, r in enumerate(blk["ranges"]):
            s0, e0, _ = snap(ws, *r)
            if blk["id"] == "19-cta":
                e0 = min(e0, PL.CTA_END)
            for s, e in PL.split_cuts(blk["src"], s0, e0):
              screen = None
              if scr is not None:
                  name = scr[0] if isinstance(scr, tuple) else scr
                  st = cursor if cursor is not None else s - OFFSET[name]
                  screen = (name, st)
                  if cursor is not None:
                      cursor += e - s
              zoom = ZOOMS[zoom_i % 2]
              if screen is None:
                  zoom_i += 1
              # nazwa = treść ujęcia (blok, zakres, ekran, zoom) — zmiana listy cięć nie miesza pamięci podręcznej
              tag = f"{screen[0]}{screen[1]:.2f}" if screen else "cam"
              # 09.12: dodatki (plansze, odsłanianie punktów, przybliżenia) też w nazwie — zmiana planu dodatków
              # odświeża ujęcie, zamiast brać stare z pamięci podręcznej
              import hashlib
              ex_hash = hashlib.sha1((FILTER_VERSION + json.dumps(clip(extras, s, e), sort_keys=True)).encode()).hexdigest()[:8]
              p = work / f"{blk['id']}-{i}-{s:.2f}-{e:.2f}-{tag}-z{zoom}-{ex_hash}.mp4"
              if not p.exists():
                  shot(p, blk["src"], s, e, screen, extras, zoom)
              shots.append((p, blk["id"], e - s))
        if blk["id"] == PL.MID_AFTER:
            mid_idx = len(shots)
        print(f"✓ {blk['id']}")
    return shots, mid_idx


def main():
    prio = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "AB"
    out = HERE / "out"; work = out / f"ep-{prio}"; work.mkdir(parents=True, exist_ok=True)
    common = out / "ep-common"; common.mkdir(exist_ok=True)

    shots, mid_idx = body_shots(prio, work)
    concat([p for p, _, _ in shots[:mid_idx]], work / "body1-raw.mp4")
    concat([p for p, _, _ in shots[mid_idx:]], work / "body2-raw.mp4")
    g1 = loudnorm(work / "body1-raw.mp4", work / "body1.mp4")
    g2 = loudnorm(work / "body2-raw.mp4", work / "body2.mp4")
    print(f"gain body1 {g1:+.1f} dB, body2 {g2:+.1f} dB")
    if "--only-body" in sys.argv:
        return

    # „W tym odcinku”
    tshots = []
    if PL.HOOK:
        import episode14_hook as H
        teasers = [(H.PIECES[k][0], H.PIECES[k][1], H.PIECES[k][2], H.PIECES[k][3]) for k in H.VARIANTS[PL.HOOK]]
    for j, (src, a, b, scr) in enumerate(teasers if PL.HOOK else PL.TEASERS):
        ws = words(src); s, e, _ = (a, b, "") if PL.HOOK else snap(ws, a, b)
        screen = None
        if scr == "E2AT":
            screen = ("E2", 1151.0 + (s - 1751.3))
        elif scr:
            name, st = scr
            screen = (name, st if st is not None else s - OFFSET[name])
        p = common / f"teaser-{j}-{src}-{s:.2f}-{e:.2f}-z{1.04 if j % 2 == 0 else 1.18}.mp4"
        if not p.exists():
            shot(p, src, s, e, screen, (), 1.04 if j % 2 == 0 else 1.18)   # 09.12 B3: 1,12 za mały skok — głowa „przeskakiwała”
        tshots.append(p)
    concat(tshots, common / "teaser-raw.mp4")
    td = dur(common / "teaser-raw.mp4")
    loudnorm(common / "teaser-raw.mp4", common / "teaser-voice.mp4")
    run(["-i", str(common / "teaser-voice.mp4"), "-loop", "1", "-i", str(TEASER_LABEL),
         "-ss", "1.5", "-i", str(MUSIC_TEASER),
         "-filter_complex",
         f"[0:v][1:v]overlay=0:0:shortest=1[v];"
         f"[2:a]volume=-13dB,afade=t=in:d=0.6,afade=t=out:st={td - 1.2:.3f}:d=1.2,atrim=0:{td:.3f}[m];"
         f"[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{td:.3f}", *VID, *AUD, str(common / "teaser.mp4")])

    # stopklatka + jingle, przedstawienie z powrotem
    run(["-sseof", "-0.05", "-i", str(common / "teaser.mp4"), "-frames:v", "1", str(common / "last.png")])
    sd = STING_AUDIO[1] - STING_AUDIO[0]
    run(["-loop", "1", "-t", f"{sd:.3f}", "-i", str(common / "last.png"), "-ss", f"{STING_AUDIO[0]}", "-t", f"{sd:.3f}", "-i", str(DORAM),
         "-map", "0:v", "-map", "1:a", "-vf", "scale=1920:1080,fps=30,format=yuv420p", *VID, *AUD, "-t", f"{sd:.3f}", str(common / "sting.mp4")])
    run(["-ss", f"{INTRO[0]}", "-t", f"{INTRO[1] - INTRO[0]:.3f}", "-i", str(DORAM), "-vf", "fps=30,format=yuv420p",
         *VID, *AUD, str(common / "intro.mp4")])
    run(["-i", str(INS_MID), "-vf", "fps=30,format=yuv420p", *VID, *AUD, str(common / "mid.mp4")])

    # „Subskrybuj” — własna plansza (kanał Mateusz Kozłowski), głos z ins-yt-sub do „kanał,”
    run(["-loop", "1", "-t", f"{SUB_LEN}", "-i", str(GFX / "subscribe.png"), "-t", f"{SUB_VOICE_END}", "-i", str(INS_SUB),
         "-filter_complex",
         f"[0:v]scale=2112:1188,zoompan=z='1+0.0006*on':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,"
         f"fade=t=in:d=0.25,format=yuv420p[v];[1:a]afade=t=out:st={SUB_VOICE_END - 0.12:.3f}:d=0.12,apad=whole_dur={SUB_LEN}[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{SUB_LEN}", *VID, *AUD, str(common / "subscribe.mp4")])
    src, a, b = PL.BYE
    shot(common / "bye-raw.mp4", src, a, b, None, (), 1.04)
    loudnorm(common / "bye-raw.mp4", common / "bye.mp4")
    D = dur(DORAM)
    run(["-ss", f"{D - ENDCARD:.3f}", "-i", str(DORAM), "-vf", "fps=30,format=yuv420p", *VID, *AUD, str(common / "endcard.mp4")])

    order = [("teaser", common / "teaser.mp4"), ("sting", common / "sting.mp4"), ("intro", common / "intro.mp4"),
             ("body1", work / "body1.mp4"), ("mid", common / "mid.mp4"), ("body2", work / "body2.mp4"),
             ("subscribe", common / "subscribe.mp4"), ("bye", common / "bye.mp4"), ("endcard", common / "endcard.mp4")]
    final = out / f"odcinek14-{prio}.mp4"
    concat([p for _, p in order], work / "final-raw.mp4")
    # 09.12: zapis przez plik tymczasowy + os.replace — ffmpeg -y nadpisuje plik w miejscu, więc twardy link
    # z final/samples (Studio) dostawał nową wersję z pominięciem versions/ i bramek B1–B3
    tmp_final = final.with_suffix(".tmp.mp4")
    run(["-i", str(work / "final-raw.mp4"), "-c", "copy", "-movflags", "+faststart", str(tmp_final)])
    os.replace(tmp_final, final)

    # rozdziały
    INSERT_IDS = {"teaser": ("teaser", "w tym odcinku (fragmenty)"), "sting": ("jingle-sting", "jingle (stopklatka)"),
                  "intro": ("ins-intro", "przedstawienie + powrót do tematu"), "mid": ("ins-mid", "zaproszenie na konsultację"),
                  "subscribe": ("ins-yt-sub", "plansza Subskrybuj"), "bye": ("ins-bye", "do zobaczenia"),
                  "endcard": ("endcard", "plansza końcowa")}
    CONN_LEN = {PL.CHAPTERS[b[5:]]: d for _, b, d in shots if b.startswith("conn-")}
    t, starts = 0.0, {}
    for name, p in order:
        starts[name] = t; t += dur(p)
    chapters = [(0.0, "W tym odcinku"), (starts["sting"], "Wstęp")]
    tb = starts["body1"]
    for i, (p, bid, d) in enumerate(shots):
        if i == mid_idx:
            tb = starts["body2"]
        if bid.startswith("conn-"):
            chapters.append((tb, PL.CHAPTERS[bid[5:]]))
        elif bid in PL.CHAPTERS and bid not in {b[5:] for _, b, _ in shots if b.startswith("conn-")} \
                and (i == 0 or shots[i - 1][1] != bid):
            chapters.append((tb, PL.CHAPTERS[bid]))
        tb += d   # czas nominalny ujęcia (concat bez strat długości)
    fmt = lambda x: f"{int(x // 60)}:{int(x % 60):02d}"
    (out / f"odcinek14-{prio}-chapters.txt").write_text("\n".join(f"{fmt(c)} {n}" for c, n in chapters) + "\n")
    (out / f"odcinek14-{prio}-parts.json").write_text(json.dumps(
        dict(starts=starts, total=t, mid_idx=mid_idx, shots=[(str(p), b, d) for p, b, d in shots],
             # 09.12 spis Studia jak ep-8-wdrozen: chapters [{t, title}] + inserts [{t, id, label, length}]
             chapters=[dict(t=round(c, 1), title=n) for c, n in chapters],
             inserts=sorted([dict(t=round(starts[n], 1), id=INSERT_IDS[n][0], label=INSERT_IDS[n][1], length=round(dur(p), 1))
                             for n, p in order if n in INSERT_IDS]
                            + [dict(t=round(c, 1), id="lacznik-" + str(k + 1), label=f"łącznik rozdziału: {n}",
                                    length=round(CONN_LEN[n], 1)) for k, (c, n) in enumerate(chapters[2:])],
                            key=lambda x: x["t"])), ensure_ascii=False, indent=1))
    print(final, f"{t / 60:.2f} min")


if __name__ == "__main__":
    main()
