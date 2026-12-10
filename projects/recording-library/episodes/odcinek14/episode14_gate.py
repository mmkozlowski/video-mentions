"""Bramka B1 dla całego odcinka 14 (MK 09.12: cztery urwania — start, 0:05, 3:23, 8:39 — w renderze sprzed bramek).

Na KAŻDYM ujęciu bieżącego planu (episode14_cuts.plan: edl + plan + SRC_CUTS + wybrany hook):
  1. edge_check.source_cuts — dźwięk za końcem / przed startem zakresu w źródle (obwiednia),
  2. tekst: transkrypcja 3 s do cięcia vs ta sama z 1,5 s dalej — ostatnie słowo urwane (prefiks dłuższego słowa
     albo „…”) = FAIL; start: pierwsze słowo jako końcówka dłuższego słowa z kontekstu = FAIL,
  3. stuk na krawędzi (edge_check.thumps),
  4. poziom pierwszych/ostatnich 20 ms (twardy start bez dołka = OSTRZEŻENIE).
Ciągła mowa (następne słowo < 0,25 s za cięciem) bez potwierdzenia w tekście = OSTRZEŻENIE, nie FAIL.

  python3.13 episode14_gate.py [AB] [--hook v1]   → out/odcinek14-gate.json + lista [mm:ss]
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import episode14_cuts as C
import episode14_plan as PL
from render_rough import words
import edge_check

# krawędzie zweryfikowane testem sklejki (transkrypcja złączonego audio, scratchpad/splice.sh) 09.12 —
# ciągła mowa po wycięciu zająknięcia/„przepraszam”/„eee”, słowo brzmi całe; stuk = początek „Klient”
VERIFIED = {
    ("bom4", 62.08): "start w dołku −60 dB po falstarcie „na to, żeby,” — sklejka 61,45|62,08: „potrzebujesz na to zamówienie?”",
    ("bom3", 1526.4): "start w najgłębszym punkcie (−34 dB) między „eee” (do 1526,37) a „sławnych”; plateau −30 dB od 1526,40 to szczelinowe „s” — sklejka 1525,70|1526,40: „w tych 80 sławnych procentach”",
    ("bom3", 1528.88): "sklejka 1528,10|1528,88: „procentach w tym podziale z Open Mercato.” (wycięte powtórzone „sławnych”)",
    ("bom3", 1277.0): "sklejka „przenieść, zmienić” cała (wycięte „eee, zmi-”)",
    ("bom3", 1280.1): "sklejka „architekturę systemu” cała (wycięte „przepraszam”)",
    ("bom3", 1280.6): "sklejka „architekturę systemu” cała (wycięte „przepraszam”)",
    ("bom4", 28.8): "„stuk” to nagłos „Klient” (transkrypcja 28,6–31,5: „Klient przysyła Excela…”)",
    ("bom3", 1764.36): "ogon −64 dB to szum tła, nie słowo",
    ("bom3", 1527.19): "„stuk” to końcówka „procentach” na poziomie mowy (−20 dB); Whisper kończy słowo 1526,96 za wcześnie — transkrypcja długiego okna: słowo całe do 1527,22",
    ("bom3", 1487.9): "ogon −53 dB to szum po „siedzisko,” — transkrypcja okna 1482–1488,0 kończy się na „siedzisko.”, bez nagłosu „możemy”",
    ("bom3", 1384.9): "mowa ciągła „ważne, żeby, żeby” bez ciszy — cięcie w najgłębszym dołku (−29 dB); sklejka: „naprawdę ważne, żeby tutaj sobie to uporządkować”",
    ("bom3", 2272.4): "koniec w oddechu −48 dB między „konsultację.” a „Dziękuję” (słowo od 2272,72)",
}
TOK = re.compile(r"[\wąćęłńóśźż%]+", re.I)


def toks(text):
    return [t.lower() for t in TOK.findall(text)]


def level(path, a, b):
    env = edge_check.envelope(edge_check.pcm(path, max(0.0, a), b))
    return max(env) if env else -120.0


def check_segment(seg, ws):
    f, s, e = seg["file"], seg["start"], seg["end"]
    out = []
    for msg in edge_check.source_cuts([seg]):
        if ("A)" in msg and seg.get("joined_next")) or ("B)" in msg and seg.get("joined_prev")):
            continue   # ciągłość w tym samym pliku (podział na bloki), nie cięcie — jak edge_check.CONTIGUOUS
        # 09.12: „ciągła mowa” NIE obniża już flagi — tak przeszło urwane „…procentach, w…” (1527,11).
        # Zwolnienie wyłącznie z wpisem VERIFIED (test sklejki / obwiednia, z powodem).
        out.append(("FAIL", "A" if "A)" in msg else "B",
                    e if "A)" in msg else s, msg.replace("cięcie 1/1 ", "")))
    tail, tail_ctx = edge_check.transcribe(f, e - 3.0, e), edge_check.transcribe(f, e - 3.0, e + 1.5)
    tt, tc = toks(tail), toks(tail_ctx)
    if tail.rstrip().endswith(("...", "…")):
        # „…” przy cięciu w środku zdania (z założenia) to nie urwane słowo — FAIL tylko, gdy słowo w kontekście dłuższe
        # 09.12: „…” na KOŃCU BLOKU = FAIL (tak przeszły „czy to będzie…” i „80 sławnych…” — dołek RMS był szczeliną
        # w środku słowa); ostrzeżenie tylko przy celowym cięciu w środku zdania (następne ujęcie z tego samego bloku)
        whole = tt and len(tc) >= len(tt) and tc[len(tt) - 1] == tt[-1]
        out.append(("OSTRZEŻENIE" if (whole and seg.get("internal_end")) else "FAIL", "A", e,
                    f"tekst kończy się „…”: „…{tail[-40:]}” (kontekst: „…{tail_ctx[-50:]}”)"))
    if tt and len(tc) >= len(tt) and tc[len(tt) - 1] != tt[-1] and tc[len(tt) - 1].startswith(tt[-1]):
        out.append(("FAIL", "A", e, f"ostatnie słowo „{tt[-1]}” to początek „{tc[len(tt) - 1]}”"))
    elif tt and len(tc) >= len(tt) and tc[len(tt) - 1] != tt[-1] and len(tt[-1]) >= 5 \
            and tc[len(tt) - 1][:len(tt[-1]) - 2] == tt[-1][:-2]:
        # 10.12 MK [0:16] „dopa… urywa”: ucięta ostatnia sylaba Whisper słyszy jako INNE pełne słowo
        # („dopasowanie” zamiast „dopasowania”) — sama kontrola „początek słowa” tego nie łapała
        out.append(("FAIL", "A", e, f"ostatnie słowo „{tt[-1]}” w kontekście brzmi „{tc[len(tt) - 1]}” — ucięta końcówka"))
    if not seg.get("internal_end") and tail.strip() and not tail.rstrip().endswith((".", "?", "!")) \
            and len(tc) > len(tt):
        # 10.12 MK [9:59] „sławnych procent… urywa”: blok przed łącznikiem / wstawką kończy się w środku zdania
        # („…procentach,” → dalej „w tym podziale z Open Mercato.”) — widz słyszy urwanie, choć słowo jest całe
        out.append(("FAIL", "A", e, f"koniec bloku w środku zdania: „…{tail[-40:]}” → dalej „{' '.join(tc[len(tt):len(tt) + 6])}…”"))
    head, head_ctx = edge_check.transcribe(f, s, s + 3.0), edge_check.transcribe(f, s - 1.5, s + 3.0)
    ht, hc = toks(head), toks(head_ctx)
    if ht and hc:
        first = ht[0]
        longer = [w for w in hc if w != first and w.endswith(first) and len(w) > len(first) + 1]
        if longer and first not in hc:
            out.append(("FAIL", "B", s, f"pierwsze słowo „{first}” to końcówka „{longer[0]}” (kontekst: „{head_ctx[:60]}…”)"))
    for h in edge_check.thumps(f, s, e, ws):
        out.append(("FAIL", "stuk", h["time"], f"stuk {h['ms']} ms, szczyt {h['peak']} dB, tło {h['floor']} dB ({h['side']})"))
    first20, last20 = level(f, s, s + 0.02), level(f, e - 0.02, e)
    if first20 > -35:
        out.append(("OSTRZEŻENIE", "B", s, f"pierwsze 20 ms {first20:.0f} dB — start bez dołka"))
    if last20 > -30:
        out.append(("OSTRZEŻENIE", "A", e, f"ostatnie 20 ms {last20:.0f} dB — koniec bez dołka"))
    return dict(seg=seg, found=out, head=head, tail=tail)


def main():
    prio = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "AB"
    if "--hook" in sys.argv:
        PL.HOOK = sys.argv[sys.argv.index("--hook") + 1]
    segs = C.plan(prio)
    for x, y in zip(segs, segs[1:]):
        if x["block"] == y["block"]:
            x["internal_end"] = True
        # łącznik rozdziału między blokami = cięcie dla widza (09.12: 1308,55 i 1345,47 przed łącznikiem)
        if x["file"] == y["file"] and 0 <= y["start"] - x["end"] < edge_check.CONTIGUOUS and y["block"] not in PL.CHAPTERS:
            x["joined_next"] = y["joined_prev"] = True
    W = {src: words(src) for src in ("bom3", "bom4")}
    with ThreadPoolExecutor(3) as ex:
        results = list(ex.map(lambda g: check_segment(g, W[g["src"]]), segs))
    rows = []
    for r in results:
        g = r["seg"]
        for level_name, cat, src_t, msg in r["found"]:
            why = VERIFIED.get((g["src"], round(src_t, 2)))
            if why and level_name == "FAIL":
                level_name, msg = "ZWERYFIK.", f"{msg} → {why}"
            t = g["t"] + (src_t - g["start"])
            rows.append(dict(level=level_name, cat=cat, t=round(t, 2), mmss=C.mmss(t), block=g["block"], src=g["src"],
                             source_t=round(src_t, 2), msg=msg))
    rows.sort(key=lambda x: x["t"])
    name = f"odcinek14-gate{'-' + PL.HOOK if PL.HOOK else ''}.json"
    (HERE / "out" / name).write_text(json.dumps(dict(segments=len(segs), rows=rows,
                                                     texts=[dict(block=r["seg"]["block"], t=r["seg"]["t"], head=r["head"],
                                                                 tail=r["tail"]) for r in results]), ensure_ascii=False, indent=1))
    for x in rows:
        print(f"{x['level']:<11} [{x['mmss']}] {x['cat']:<4} {x['block']} ({x['src']} {x['source_t']}): {x['msg']}")
    fails = sum(x["level"] == "FAIL" for x in rows)
    ver = sum(x["level"] == "ZWERYFIK." for x in rows)
    print(f"\n{len(segs)} ujęć · FAIL {fails} · zweryfikowane {ver} · OSTRZEŻENIE {len(rows) - fails - ver}")


if __name__ == "__main__":
    main()
