import sys, re, subprocess, os
sys.path.insert(0, "/Users/mac/Youtube Projects/27-11/_robocze")
from render_rough import CAM
D = "/private/tmp/claude-501/s/647493131570/scratchpad/yy"; os.makedirs(D, exist_ok=True)
def tr(path):
    subprocess.run(["mlx_whisper", path, "--model", "mlx-community/whisper-large-v3-turbo", "--language", "pl", "--output-format", "txt", "--output-dir", D], capture_output=True)
    return open(os.path.join(D, os.path.basename(path)[:-4] + ".txt")).read().strip()
norm = lambda t: re.sub(r"[^\wąćęłńóśźż ]", "", t.lower()).split()
S = CAM["bom3"]
for line in sys.stdin:
    a, b = map(float, line.split()[:2])
    pa, pb = a - 0.06, b + 0.06
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(pa - 3), "-to", str(pb + 3), "-i", S, "-ac", "1", "-ar", "16000", f"{D}/full.wav"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(pa - 3), "-to", str(pa), "-i", S, "-ac", "1", "-ar", "16000", f"{D}/p1.wav"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(pb), "-to", str(pb + 3), "-i", S, "-ac", "1", "-ar", "16000", f"{D}/p2.wav"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{D}/p1.wav", "-i", f"{D}/p2.wav", "-filter_complex", "[0][1]acrossfade=d=0.012", f"{D}/cut.wav"])
    f, c = tr(f"{D}/full.wav"), tr(f"{D}/cut.wav")
    nf, nc = norm(f), norm(c)
    verdict = "WYPEŁNIACZ" if nf == nc else ("SŁOWO?" if len(nc) < len(nf) else "INNE")
    print(f"{a:.2f}-{b:.2f} {verdict}\n   full: {f}\n   cut : {c}", flush=True)
