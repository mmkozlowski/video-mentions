"""Skaner wypełniaczy: garb o stałym poziomie (rozrzut ≤ 4 dB) 0,35–0,9 s, z dołkami ≥ 12 dB niżej po obu stronach,
w zakresach trzymanych w odcinku. Wypisuje kandydatów z kontekstem słów Whispera."""
import sys, json, math
sys.path.insert(0, "/Users/mac/orca/workspaces/video-mentions/rolki-odcinek14/projects/recording-library/tools")
sys.path.insert(0, "/Users/mac/Youtube Projects/27-11/_robocze")
import edge_check as E
from render_rough import CAM, words
seg = json.load(open("/Users/mac/orca/workspaces/video-mentions/rolki-odcinek14/projects/recording-library/build/library/ep-bom/segments.json"))
out = []
for x in seg:
    if x["block"] in ("teaser",) or x["src"] not in CAM: continue
    a, b = x["start"], x["end"]
    s = E.pcm(CAM[x["src"]], a, b); n = int(E.SR * 0.01)
    v = [20 * math.log10(math.sqrt(sum(q * q for q in s[i:i + n]) / n) / 32768 + 1e-9) for i in range(0, len(s) - n + 1, n)]
    ws = words(x["src"])
    i = 0
    while i < len(v):
        if v[i] < -32: i += 1; continue
        j = i
        while j < len(v) and v[j] >= -32: j += 1
        run = v[i:j]; L = (j - i) / 100
        if 0.35 <= L <= 0.9:
            core = sorted(run)[len(run) // 10: len(run) - len(run) // 10] or run
            spread = max(core) - min(core)
            pre = min(v[max(0, i - 10):i] or [0]); post = min(v[j:j + 10] or [0])
            if spread <= 4.5 and pre < min(core) - 12 and post < min(core) - 12:
                t0 = a + i / 100
                ctx = " ".join(w["word"].strip() for w in ws if t0 - 1.5 <= w["start"] < t0 + L + 1.5)
                out.append((round(x["t"] + i / 100, 1), x["block"], round(t0, 2), round(t0 + L, 2), round(spread, 1), ctx))
        i = j
for o in out: print(*o, sep=" | ")
print(len(out), "kandydatów", file=sys.stderr)
