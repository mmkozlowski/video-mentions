"""Napisy SRT do gotowego odcinka: transkrypcja GOTOWEGO pliku (mlx whisper, czasy słów) + poprawki nazw.

Użycie:  python3 make_captions.py out/odcinek14-AB.mp4
Wynik:   out/odcinek14-AB.srt (do wgrania w YouTube Studio) + out/odcinek14-AB.words.json (do kontroli sklejek)
"""
import json, re, subprocess, sys
from pathlib import Path

MAX_LINE, MAX_CUE, MAX_DUR, GAP_BREAK = 42, 84, 6.0, 0.6

# Whisper → poprawny zapis (WYTYCZNE-MONTAZU §8: napisy z tego, co pada, nazwy poprawione ręcznie)
FIXES = [
    (r"\bOpen ?Mercator\b", "Open Mercato"), (r"\bOpenMercato\b", "Open Mercato"),
    (r"\bbom\b", "BOM"), (r"\bBom\b", "BOM"), (r"\b[Bb]ill of [Mm]aterials\b", "bill of materials"),
    (r"\bbo of materials\b", "bill of materials"),
    (r"\bWhisper Flow\b", "Wispr Flow"), (r"\bZabowienie\b", "Zamówienie"), (r"\bnadatkiem\b", "naddatkiem"),
    (r"\bz demie\b", "w demie"), (r"\bSzwalniat nie\b", "Szwalnia tnie"), (r"\bw każdej filmie\b", "w każdej firmie"),
    (r"\bwie pozycję na czerwono\b", "dwie pozycje na czerwono"), (r"\bkorowych\b", "core'owych"),
    (r"\bkorowego\b", "core'owego"), (r"\bGarden House Leidenhof\b", "Gartenhaus Lindenhof"),
    (r"\bKlientce na piątek damy radę\b", "Klient chce na piątek, damy radę?"),
    (r"(\d) ,(\d)", r"\1,\2"), (r"(\d) -(\w)", r"\1-\2"), (r"(\d) %", r"\1%"), (r"\bPDF -ie\b", "PDF-ie"),
    (r"\bClaude Cod\b", "Claude Code"), (r"\b[Ww]ie pozycję na czerwono\b", "dwie pozycje na czerwono"),
    (r"\b[Kk]lientce na piątek damy radę\.?", "Klient chce na piątek, damy radę?"), (r"\bBOM of materials\b", "Bill of materials"),
    (r"\be -commerce\b", "e-commerce"), (r"\bz dodatkiem na krojenie\b", "z naddatkiem na krojenie"),
    (r"\bz wysyłka\b", "z wysyłkami"), (r"\b80 sławnych procesach\b", "80 sławnych procentach"),
]

# pojedyncze słowa źle usłyszane przez Whisper (działa też, gdy fraza przechodzi przez granicę napisu); "" = usuń
WORD_FIXES = {"zreszycie": "zeszycie", "dopasowość.": "dopasowania.", "karce,": "kartce,", "gręce,": "granice,",
              "zdefiniowa": "zdefiniowana", "podtrzymy.": "potrzebne.", "podtrzymać.": "potrzebne.", "komendujcie.": "komentarze.",
              "Whisper": "Wispr", "Garden": "Gartenhaus", "House": "", "Leidenhof": "Lindenhof", "systemu": None}
KEEP_CAPS = {"Open", "Mercato", "BOM", "Excel", "Excela", "Excelu", "AI", "Whatsapp", "WhatsApp", "Linkedin", "LinkedIn", "Wispr",
             "Flow", "Gartenhaus", "Lindenhof", "Markdown", "CSV", "PDF", "Mateusz", "Kozłowski", "Ty", "Ci", "Cię", "Ciebie",
             "Tobie", "Twojej", "Twój", "Twojego", "Twoim", "Twoich", "Wam", "Was", "Wasza", "Waszego", "Waszych", "Bill", "Dziś"}


def transcribe(video, out_dir):
    wav = out_dir / (video.stem + ".wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    subprocess.run(["mlx_whisper", str(wav), "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl",
                    "--word-timestamps", "True", "--condition-on-previous-text", "False",
                    "--output-dir", str(out_dir), "--output-format", "json"], check=True, capture_output=True)
    wav.unlink()
    return json.load(open(out_dir / (video.stem + ".json")))


def fix(text):
    for a, b in FIXES:
        text = re.sub(a, b, text)
    return re.sub(r"(osoby\.) I (16 na 16)", r"\1 \2", text)   # zbłąkane „I” na sklejce fragmentów zapowiedzi


def clean(words):
    """Sklej tokeny bez spacji (Whisper dzieli „podzieli|ć”), popraw słowa, zdejmij wielkie litery w środku zdania."""
    out = []
    for w in words:
        tok = w["word"]
        if out and not tok.startswith(" ") and not tok.strip()[:1] in "%":
            out[-1] = {**out[-1], "word": out[-1]["word"] + tok, "end": w["end"]}
            continue
        out.append({**w, "word": tok})
    res = []
    for i, w in enumerate(out):
        t = w["word"].strip()
        if t in WORD_FIXES:
            if WORD_FIXES[t] is None:   # „systemu w firmach” → „systemów”
                nxt = out[i + 1]["word"].strip() if i + 1 < len(out) else ""
                t = "systemów" if nxt == "w" and i + 2 < len(out) and out[i + 2]["word"].strip().startswith("firmach") else t
            else:
                t = WORD_FIXES[t]
        if not t:
            continue
        prev = res[-1]["word"] if res else "."
        if t[:1].isupper() and prev[-1:] not in ".?!" and t.strip(".,?!:") not in KEEP_CAPS and not t.isupper():
            t = t[:1].lower() + t[1:]
        res.append({**w, "word": t})
    return res


def cues(words):
    out, cur = [], []
    def flush():
        if cur:
            out.append((cur[0]["start"], cur[-1]["end"], " ".join(w["word"].strip() for w in cur)))
            cur.clear()
    for i, w in enumerate(words):
        if cur:
            text = " ".join(x["word"].strip() for x in cur + [w])
            if (len(text) > MAX_CUE or w["start"] - cur[-1]["end"] > GAP_BREAK or w["end"] - cur[0]["start"] > MAX_DUR):
                flush()
        cur.append(w)
        if w["word"].strip()[-1:] in ".?!" and len(" ".join(x["word"].strip() for x in cur)) > 30:
            flush()
    flush()
    return out


def two_lines(text):
    if len(text) <= MAX_LINE:
        return text
    mid, best = len(text) / 2, None
    for m in re.finditer(" ", text):
        if best is None or abs(m.start() - mid) < abs(best - mid):
            best = m.start()
    return text[:best] + "\n" + text[best + 1:]


def ts(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def main():
    video = Path(sys.argv[1]).resolve()
    wj = video.parent / (video.stem + ".words.json")
    if "--reuse" in sys.argv and wj.exists():
        words = json.load(open(wj))
    else:
        data = transcribe(video, video.parent)
        words = [w for s in data["segments"] for w in s.get("words", [])]
        wj.write_text(json.dumps(words, ensure_ascii=False))
    words = clean(words)
    lines = []
    for i, (a, b, text) in enumerate(cues(words), 1):
        lines.append(f"{i}\n{ts(a)} --> {ts(max(b, a + 0.8))}\n{two_lines(fix(text))}\n")
    (video.parent / (video.stem + ".srt")).write_text("\n".join(lines))
    print(video.with_suffix(".srt"), len(lines), "napisów")


if __name__ == "__main__":
    main()
