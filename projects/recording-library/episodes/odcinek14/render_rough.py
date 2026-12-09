"""Zgrubny montaż odcinka 14 z edl_odcinek14.py — podgląd fazy 1 (bez grafik, napisów, muzyki).

Użycie:  python3 render_rough.py [A|AB]      (domyślnie AB = wszystkie bloki A i B)
Wynik:   out/odcinek14-zgrubny-<prio>.mp4 + out/odcinek14-zgrubny-<prio>-rozdzialy.txt
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import edl_odcinek14 as E

CAM = {
    "bom3": ROOT / "BOM moduł w firmie produkujacej meble" / "bom3.mov",
    "bom4": ROOT / "BOM moduł w firmie produkujacej meble" / "bom4.mov",
    "om1": ROOT / "BOM moduł w firmie produkujacej meble" / "om1.mov",
}
SCREEN = {
    "E2": ROOT / "BOM moduł w firmie produkujacej meble" / "Ekran nagrany" / "cursorful-video-1795983395344.mp4",
    "E3": ROOT / "BOM moduł w firmie produkujacej meble" / "Ekran nagrany" / "cursorful-video-1795987374124.mp4",
}
OFFSET = {"E2": E.E2_OFFSET, "E3": E.E3_OFFSET}
PRE, POST = 0.12, 0.15

def words(src):
    d = json.load(open(HERE / "transkrypt" / f"{src}.json"))
    return [w for s in d["segments"] for w in s.get("words", [])]

def snap(ws, a, b, xs=None, xe=None):
    """[a,b) wybiera słowa po starcie; xs/xe = dokładne granice z ciszy w sygnale (gdy czasy słów są złe)."""
    if xs is not None and xe is not None:
        return xs, xe, ""
    idx = [k for k, w in enumerate(ws) if a <= w["start"] < b]
    if not idx:
        raise SystemExit(f"pusty przedział {a}-{b}")
    inside = [ws[k] for k in idx]
    st = max(0.0, inside[0]["start"] - PRE)
    en = inside[-1]["end"] + POST
    if idx[0] > 0:
        st = max(st, ws[idx[0] - 1]["end"] + 0.03)   # nie wchodź w poprzednie słowo
    if idx[-1] + 1 < len(ws):
        en = min(en, ws[idx[-1] + 1]["start"] - 0.03)  # ani w następne
    st = xs if xs is not None else st
    en = xe if xe is not None else en
    return st, en, " ".join(w["word"].strip() for w in inside)

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-2000:]); raise SystemExit(1)

def main():
    prio = sys.argv[1] if len(sys.argv) > 1 else "AB"
    out = HERE / "out"; seg_dir = out / f"seg-{prio}"; seg_dir.mkdir(parents=True, exist_ok=True)
    cache = {}
    parts, chapters, t_out = [], [], 0.0
    vid = "-c:v h264_videotoolbox -b:v 8M -pix_fmt yuv420p -r 30".split()
    aud = "-c:a aac -b:a 192k -ar 48000 -ac 2".split()
    for blk in E.BLOCKS:
        if blk["prio"] not in prio:
            continue
        ws = cache.setdefault(blk["src"], words(blk["src"]))
        chapters.append(f"{int(t_out//60):02d}:{t_out%60:04.1f}  {blk['id']}  [{blk['prio']}]")
        scr = blk["screen"]; cursor = scr[1] if isinstance(scr, tuple) else None
        for i, r in enumerate(blk["ranges"]):
            s, e, _ = snap(ws, *r); dur = e - s
            f = seg_dir / f"{blk['id']}-{i}.mp4"
            afade = f"afade=t=in:d=0.012,afade=t=out:st={dur-0.012:.3f}:d=0.012"
            if scr is None:
                cmd = ["ffmpeg", "-y", "-ss", f"{s:.3f}", "-t", f"{dur:.3f}", "-i", str(CAM[blk["src"]]),
                       "-vf", "scale=1920:1080:flags=lanczos,setsar=1", "-af", afade, *vid, *aud, str(f)]
            else:
                name = scr[0] if isinstance(scr, tuple) else scr
                st = cursor if cursor is not None else s - OFFSET[name]
                if cursor is not None:
                    cursor += dur
                cmd = ["ffmpeg", "-y", "-ss", f"{max(st,0):.3f}", "-t", f"{dur:.3f}", "-i", str(SCREEN[name]),
                       "-ss", f"{s:.3f}", "-t", f"{dur:.3f}", "-i", str(CAM[blk["src"]]),
                       "-filter_complex",
                       "[0:v]fps=30,scale=1728:1080,pad=1920:1080:96:0:color=0x111111[s];"
                       "[1:v]scale=400:-2[c];[s][c]overlay=W-w-24:H-h-24,setsar=1[v]",
                       "-map", "[v]", "-map", "1:a", "-af", afade, *vid, *aud, str(f)]
            run(cmd); parts.append(f); t_out += dur
        print(f"✓ {blk['id']}")
    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    final = out / f"odcinek14-zgrubny-{prio}.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(final)])
    (out / f"odcinek14-zgrubny-{prio}-rozdzialy.txt").write_text("\n".join(chapters) + f"\n{int(t_out//60):02d}:{t_out%60:04.1f}  KONIEC\n")
    print(final, f"{t_out/60:.1f} min")

if __name__ == "__main__":
    main()
