"""Cold open odcinka 14 od nowa (MK 09.12: „zaczyna się od MU… i urywa się”, „ma być hook, a nie urwane zdanie”).

Każde zdanie domknięte, granice w dołkach obwiedni RMS (nie na znacznikach Whispera — „systemu” kończy się 0,3 s po
jego znaczniku, „człowiekowi” 0,45 s po). Warianty → ~/tailnet-pliki/odcinek14-hook/hook-<v>.mp4 (z jinglem na końcu,
żeby było słychać przejście do wstępu).

  python3.13 episode14_hook.py [v1 v2 v3]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_episode as R

OUT = Path.home() / "tailnet-pliki" / "odcinek14-hook"
E2_AT = lambda s: ("E2", 1151.0 + (s - 1751.3))   # „System nie zgaduje…” — ten sam ekran co w teaserze 30.11

# (źródło, start, koniec, ekran) — start/koniec w ciszy wg obwiedni (09.12)
PIECES = {
    "czas":      ("bom4", 54.20, 58.92, None),          # „Ile czasu może zająć Ci przepisanie tego do systemu?”
    "zeszyt":    ("bom4", 69.20, 75.84, None),          # „W jednej firmie meblowej cała wiedza o tym, z czego jest każdy wyrób, siedziała w zeszycie jednej osoby.”
    "osoba":     ("bom4", 118.96, 124.32, None),        # „To działa, dopóki ta jedna osoba jest w pracy. Jak jej nie ma, wszystko się staje i sypie.”
    "sypie":     ("bom4", 121.30, 124.32, None),        # „Jak jej nie ma, wszystko się staje i sypie.”
    "16na16":    ("bom3", 741.68, 746.52, ("E2", None)),  # „16 na 16 rozpoznał, znalazł 100% dopasowania.” — 10.12 MK [0:16] „dopa… urywa”: 746,08 = „dopasowanie-”, całe do dołka 746,52
    "niezgaduje": ("bom3", 1757.05, 1764.36, "E2AT"),   # „System nie zgaduje na siłę. Jeśli czegoś nie ma w katalogu, mówi to wprost i zostawia decyzję człowiekowi.”
}
VARIANTS = {
    "v1": ["czas", "zeszyt", "16na16"],                 # pytanie → napięcie → spłata (~15 s)
    "v2": ["zeszyt", "osoba", "niezgaduje"],            # zeszyt → ryzyko → uczciwy system (~19 s)
    "v3": ["czas", "zeszyt", "sypie", "16na16"],        # pytanie → zeszyt → „staje i sypie” → 16 na 16 (~18 s)
}


def render(name):
    work = R.HERE / "out" / "hook"; work.mkdir(parents=True, exist_ok=True)
    parts = []
    for j, key in enumerate(VARIANTS[name]):
        src, s, e, scr = PIECES[key]
        screen = None
        if scr == "E2AT":
            screen = E2_AT(s)
        elif scr:
            screen = (scr[0], s - R.OFFSET[scr[0]])
        p = work / f"{key}-{s:.2f}-{e:.2f}.mp4"
        if not p.exists():
            R.shot(p, src, s, e, screen, (), 1.04 if j % 2 == 0 else 1.12)
        parts.append(p)
    R.concat(parts, work / f"{name}-raw.mp4")
    td = R.dur(work / f"{name}-raw.mp4")
    R.loudnorm(work / f"{name}-raw.mp4", work / f"{name}-voice.mp4")
    R.run(["-i", str(work / f"{name}-voice.mp4"), "-loop", "1", "-i", str(R.TEASER_LABEL), "-ss", "1.5", "-i", str(R.MUSIC_TEASER),
           "-filter_complex",
           f"[0:v][1:v]overlay=0:0:shortest=1[v];"
           f"[2:a]volume=-13dB,afade=t=in:d=0.6,afade=t=out:st={td - 1.2:.3f}:d=1.2,atrim=0:{td:.3f}[m];"
           f"[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
           "-map", "[v]", "-map", "[a]", "-t", f"{td:.3f}", *R.VID, *R.AUD, str(work / f"{name}-teaser.mp4")])
    # stopklatka + jingle jak w odcinku — słychać, że hook domyka się przed wstępem
    R.run(["-sseof", "-0.05", "-i", str(work / f"{name}-teaser.mp4"), "-frames:v", "1", str(work / f"{name}-last.png")])
    sd = R.STING_AUDIO[1] - R.STING_AUDIO[0]
    R.run(["-loop", "1", "-t", f"{sd:.3f}", "-i", str(work / f"{name}-last.png"), "-ss", f"{R.STING_AUDIO[0]}", "-t", f"{sd:.3f}",
           "-i", str(R.DORAM), "-map", "0:v", "-map", "1:a", "-vf", "scale=1920:1080,fps=30,format=yuv420p", *R.VID, *R.AUD,
           "-t", f"{sd:.3f}", str(work / f"{name}-sting.mp4")])
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / f"hook-{name}.mp4"
    R.concat([work / f"{name}-teaser.mp4", work / f"{name}-sting.mp4"], work / f"{name}-final.mp4")
    R.run(["-i", str(work / f"{name}-final.mp4"), "-c", "copy", "-movflags", "+faststart", str(final)])
    print(f"✓ {final} ({td:.1f} s + jingle)")
    return final, td


if __name__ == "__main__":
    for v in sys.argv[1:] or list(VARIANTS):
        render(v)
