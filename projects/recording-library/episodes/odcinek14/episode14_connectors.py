"""Łączniki przed rozdziałami odcinka 14 — wzorzec ep-8-wdrozen (MK 09.12: „tutaj są rozdziały i wstawki i to tak
zawsze ma wyglądać”).

Dwie formy jak ins-case-6…12 w ep-8-wdrozen (package.py: beat/burst i broll z kickerem):
  (a) „forest”: tło #071B15, bursztynowa pigułka serii „AI W PRAKTYCE · W FIRMIE”, miętowy nadtytuł Space Mono,
      jedno wielkie słowo z poświatą (wejście scale 0 → 1,08 → 1), podtytuł; błysk bieli na wejściu, SFX uderzenie-4;
  (b) scena: ujęcie AI na pełny ekran z plakietką „Ujęcie wygenerowane przez AI”, tag Space Mono
      „ROZDZIAŁ N · …” i duży tytuł z miętowym akcentem; błysk bieli, SFX whoosh-2.
W ep-8-wdrozen pod łącznikiem był głos z dogrywki; do odcinka 14 dogrywek nie ma, więc łącznik ma pod spodem
krótki podkład (tlo2) i efekt. Tytuł łącznika = tytuł rozdziału w opisie YouTube (episode14_plan.CHAPTERS).

  python3.13 episode14_connectors.py         → graphics/conn-*.png + out/ep-common/conn-*.mp4
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_graphics as G
import episode14_plan as PL

LIB = Path("/Users/mac/orca/workspaces/video-mentions/rolki-odcinek14/projects/recording-library")
SFX = LIB / "assets" / "sfx"
MUSIC = Path.home() / "Repo/video-mentions/projects/recording-library/assets/music/tlo2.mp3"
BROLL = LIB / "assets" / "broll" / "hf" / "video"
OUT = HERE / "out" / "ep-common"
VID = "-c:v h264_videotoolbox -b:v 10M -maxrate 14M -pix_fmt yuv420p -r 30 -profile:v high".split()
AUD = "-c:a aac -b:a 192k -ar 48000 -ac 2".split()
LEN_A, LEN_B = 3.0, 3.6
AUDIO_VERSION = "2026-12-09b"   # zmiana poziomów dźwięku → nowe pliki łączników (pamięć podręczna po treści)

# blok rozdziału → forma. (a): (nadtytuł, wielkie słowo, podtytuł) — słowo + podtytuł czytają się jak tytuł rozdziału.
# (b): (ujęcie AI, tag, tytuł z *akcentem*). Sceny bez danych klienta, branża tapicerska / produkcja.
FORMS = {
    "01-hak": ("a", "Na start", "ZAMÓWIENIE", "po niemiecku" + ("" if PL.E.CUT_18 else ", 18 pozycji")),
    "03-przejscie": ("a", "Katalog", "3 POZIOMY", "wyrobów i tkanina poza BOM-em"),
    "05-materialy": ("a", "W systemie", "MATERIAŁY", "filtry, perspektywy, eksport"),
    "06-pola-na-start": ("a", "Pytanie", "ILE PÓL", "na start?"),
    "07-tkaniny": ("b", "h05-szwalnia-meble-ogrodowe.mp4", "Szwalnia · tkaniny", "*Tkaniny* i ceny za metr"),
    "08-wyrob-i-kalkulator": ("a", "Poduszka", "BOM", "i kalkulator na 200 sztuk"),
    "09-produkt-koncowy": ("b", "h15-kierownik-produkcji-tablet.mp4", "Produkcja · wyrób", "Produkt końcowy z *półproduktów*"),
    "10-import": ("a", "16 na 16", "IMPORT", "Excela klienta: 16 na 16"),
    "11-brak-dopasowania": ("a", "A jak nie pasuje?", "BRAK", "dopasowania i zapotrzebowanie"),
    "13-zamowienie-karta-etykiety": ("b", "h06-etykiety-kody.mp4", "Zamówienie · produkcja", "Zamówienie, karta produkcyjna, *etykiety*"),
    "14-om-w-pudelku": ("b", "h12-konsultacja-na-hali.mp4", "System · od ręki", "Co daje *Open Mercato* od ręki"),
    "15-logi": ("a", "Kto, co, kiedy", "LOGI", "audytu"),
    "16-zakladka-intro": ("a", "Agent dodaje", "ZAKŁADKA", "w karcie klienta"),
    "18-granice": ("a", "Żeby nie było, że to magia", "GRANICE", "kiedy Excel wystarczy"),
    "19-cta": ("a", "Na koniec", "CO DALEJ", ""),
}

BG = "#071B15"
CSS = f"""
.full{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#0B2A20 0%,{BG} 62%,#04120D 100%)}}
.col{{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px}}
.pill2{{display:inline-block;background:#F4A72A;color:#0E1F1A;font:800 28px 'PJ',sans-serif;letter-spacing:.14em;text-transform:uppercase;padding:8px 22px;border-radius:999px}}
.lab{{font:700 34px 'SM',monospace;letter-spacing:.18em;text-transform:uppercase;color:#2FD3A0}}
.num{{font:800 330px 'PJ',sans-serif;line-height:1;letter-spacing:-.03em;color:#2FD3A0;filter:drop-shadow(0 0 70px rgba(47,211,160,.33))}}
.bot{{font:800 46px 'PJ',sans-serif;color:#fff}}
.grad{{position:absolute;left:0;right:0;bottom:0;height:520px;background:linear-gradient(to top,rgba(4,14,10,.92),rgba(4,14,10,0))}}
.tag{{position:absolute;left:62px;bottom:178px;font:700 32px 'SM',monospace;letter-spacing:.12em;text-transform:uppercase;color:#F4A72A;background:rgba(8,20,16,.82);padding:8px 18px;border-radius:6px}}
.ttl{{position:absolute;left:60px;bottom:62px;font:800 96px 'PJ',sans-serif;color:#fff;letter-spacing:-.02em}}
.ttl em{{color:#2FD3A0;text-shadow:none}}
.ai{{position:absolute;right:42px;top:38px;display:flex;align-items:center;gap:12px;background:rgba(12,12,12,.72);color:#fff;font:500 26px 'DM',sans-serif;padding:8px 20px 8px 10px;border-radius:999px}}
.ai b{{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:50%;background:#fff;color:#111;font:800 18px 'PJ',sans-serif}}
"""


def num_size(word):
    return min(330, int(1500 / max(1, len(word)) * 1.55))


def layers(bid, n):
    """PNG warstw łącznika: (a) base / label / word / bottom, (b) overlay."""
    f = FORMS[bid]
    if f[0] == "a":
        _, kicker, word, bottom = f
        # warstwy w tych samych miejscach: każda renderuje cały układ, ale widoczna jest tylko jej część
        def col(show):
            vis = lambda k: "" if k in show else "visibility:hidden"
            return (f'<div class="col"><div class="pill2" style="{vis("pill")}"><b style="margin-right:.45em">AI</b>w praktyce · w firmie</div>'
                    f'<div class="lab" style="{vis("lab")}">Rozdział {n} · {G.html.escape(kicker)}</div>'
                    f'<div class="num" style="font-size:{num_size(word)}px;{vis("num")}">{G.html.escape(word)}</div>'
                    f'<div class="bot" style="{vis("bot")}">{G.html.escape(bottom) or "&nbsp;"}</div></div>')
        return {f"conn-{bid}-base": '<div class="full"></div>' + col({"pill"}),
                f"conn-{bid}-lab": col({"lab"}), f"conn-{bid}-num": col({"num"}), f"conn-{bid}-bot": col({"bot"})}
    _, video, tag, title = f
    return {f"conn-{bid}-over": f'<div class="grad"></div><div class="ai"><b>AI</b>Ujęcie wygenerowane przez AI</div>'
                                f'<div class="tag">Rozdział {n} · {G.html.escape(tag)}</div>'
                                f'<div class="ttl" style="font-size:{min(96, int(1700 / max(1, len(title.replace("*", ""))) * 1.85))}px">{G.e(title)}</div>'}


def build_png(name, body):
    h = G.OUT / f"{name}.html"
    h.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{G.FONT_CSS}{CSS}</style></head><body>{body}</body></html>')
    subprocess.run([G.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                    "--window-size=1920,1080", "--virtual-time-budget=1500", f"--screenshot={G.OUT / (name + '.png')}", h.as_uri()],
                   check=True, capture_output=True)


def run(cmd):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *cmd], check=True)


def audio_chain(length, sfx, sfx_db):
    # podkład z fade in/out + efekt na wejściu (jak SFX_FOR w package.py: burst → uderzenie-4 −14, broll → whoosh-2 −20)
    return (f"[1:a]atrim=0:{length},volume=-20dB,afade=t=in:d=0.3,afade=t=out:st={length - 0.6:.2f}:d=0.6[m];"
            f"[2:a]volume={sfx_db}dB,adelay=80|80[s];[m][s]amix=inputs=2:duration=first:normalize=0,"
            f"aformat=sample_rates=48000:channel_layouts=stereo[a]")


def render(bid, n, out):
    f = FORMS[bid]
    flash = "color=white:s=1920x1080:r=30:d=0.3,format=rgba,fade=t=in:d=0.1:alpha=1,fade=t=out:st=0.1:d=0.2:alpha=1"
    if f[0] == "a":
        L = LEN_A
        g = {k: G.OUT / f"conn-{bid}-{k}.png" for k in ("base", "lab", "num", "bot")}
        # słowo: scale 0 → 1,08 (0,55 s, power3.out) → 1 (0,15 s), start 0,25 s; nadtytuł 0,1 s; podtytuł 0,95 s
        sc = ("if(lt(t,0.25),0.01,if(lt(t,0.8),0.01+1.07*(1-pow(1-(t-0.25)/0.55,3)),if(lt(t,0.95),1.08-0.08*(t-0.8)/0.15,1)))")
        fc = (f"[0:v]format=rgba[b];[3:v]format=rgba,fade=t=in:st=0.1:d=0.3:alpha=1[l];"
              f"[4:v]format=rgba,scale=w='max(2,trunc(1920*{sc}/2)*2)':h='max(2,trunc(1080*{sc}/2)*2)':eval=frame[n];"
              f"[5:v]format=rgba,fade=t=in:st=0.95:d=0.4:alpha=1[o];"
              f"[b][l]overlay=0:0[x1];[x1][n]overlay=x='(W-w)/2':y='(H-h)/2':eval=frame[x2];[x2][o]overlay=0:0[x3];"
              f"{flash}[fl];[x3][fl]overlay=0:0:eof_action=pass,format=yuv420p[v];" + audio_chain(L, "uderzenie-4.mp3", -18))
        inputs = ["-loop", "1", "-t", f"{L}", "-i", str(g["base"]), "-ss", "4", "-i", str(MUSIC), "-i", str(SFX / "uderzenie-4.mp3"),
                  "-loop", "1", "-t", f"{L}", "-i", str(g["lab"]), "-loop", "1", "-t", f"{L}", "-i", str(g["num"]),
                  "-loop", "1", "-t", f"{L}", "-i", str(g["bot"])]
    else:
        L = LEN_B
        over = G.OUT / f"conn-{bid}-over.png"
        fc = (f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,trim=0:{L},setpts=PTS-STARTPTS,format=rgba[b];"
              f"[3:v]format=rgba,fade=t=in:st=0.15:d=0.35:alpha=1[o];[b][o]overlay=x=0:y='if(lt(t,0.5),40*(1-t/0.5),0)'[x];"
              f"{flash}[fl];[x][fl]overlay=0:0:eof_action=pass,format=yuv420p[v];" + audio_chain(L, "whoosh-2.mp3", -24))
        inputs = ["-stream_loop", "-1", "-i", str(BROLL / f[1]), "-ss", "4", "-i", str(MUSIC), "-i", str(SFX / "whoosh-2.mp3"),
                  "-loop", "1", "-t", f"{L}", "-i", str(over)]
    run([*inputs, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{L}", *VID, *AUD, str(out)])
    return L


def chapter_numbers():
    return {bid: k + 1 for k, bid in enumerate(b for b in PL.CHAPTERS)}


def build_all(only=()):
    OUT.mkdir(parents=True, exist_ok=True)
    G.OUT.mkdir(exist_ok=True)
    made = {}
    for bid, n in chapter_numbers().items():
        if only and bid not in only:
            continue
        key = json.dumps([FORMS[bid], AUDIO_VERSION], ensure_ascii=False)
        import hashlib
        out = OUT / f"conn-{bid}-{hashlib.sha1(key.encode()).hexdigest()[:8]}.mp4"
        if not out.exists():
            for name, body in layers(bid, n).items():
                build_png(name, body)
            render(bid, n, out)
        made[bid] = out
        print("✓ łącznik", bid, out.name)
    return made


if __name__ == "__main__":
    build_all(tuple(sys.argv[1:]))
