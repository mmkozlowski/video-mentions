"""Źródła biblioteki nagrań — jedyne miejsce, w którym siedzą ścieżki do surówki.

Surówka (7 GB z MacBooka, 1280×720, 30 fps, mono 48 kHz) leży POZA repo,
w Downloads. Wszystko inne liczy się względem katalogu projektu.
"""
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"
BUILD = PROJECT / "build"
WORK = BUILD / "work"
TRANSCRIPTS = DATA / "transcripts"   # Whisper large-v3-turbo, czasy słów — podstawa wszystkich cięć
LIBRARY = BUILD / "library"          # wycięte klipy — odtwarzalne z clips.json

RAW_DIR = Path.home() / "Downloads" / "nagrywki pazdziernik 2026"
YT_DIR = Path.home() / "Youtube Projects"

SOURCES = {
    "session": RAW_DIR / "nagrywki reklamy i pozniej spokojne flow .mov",
    "doram": RAW_DIR / "doram.mov",
    "vacuactiv": RAW_DIR / "vacuactiv.mov",
    # starsze odcinki kanału (nagrania z września/października), też poza repo
    "vibecoding": YT_DIR / "odcinek-cloud vs openmerrcaot.mov",          # Claude vs Open Mercato (czysta wersja S11)
    "module-build": YT_DIR / "budowanie - modulu.mov",                    # S12 cz. 1 — od 8:00 obraz rozmyty
    "module-retake": YT_DIR / "moduly-dogrywka.mov",                      # S12 cz. 2 — specyfikacja → powtarzalność
    "om-intro": YT_DIR / "S-10 - czym jest OM" / "Surowy" / "01 - czym jest OM.mov",  # S-10, opublikowany
    "om-retake": YT_DIR / "dogrywka_01.mov",                              # dogrywki S-10: hook „Excel działa”, społeczność
    "inserts": YT_DIR / "openmerxat-wstawki.mov",                         # przerywniki o usługach: przedstawienie, zaproszenie, zamknięcie
    # dogrywki audio 16.11 (sam głos, lista 43 kwestii: vault marketing/content/youtube/2026-11-15-do-dogrania.md)
    # m4a z telefonu → .mov z czarnym obrazem (tools/dubs_ingest.py), bo cut.py tnie obraz i dźwięk razem
    "dubs": PROJECT / "raw" / "2026-11-16-dogrywki-audio" / "dogrywki.mov",
    # rolki z nagrań 27.11 (vault: marketing/content/youtube/_obrobka-2026-11-29-top10.md) — cięte poza biblioteką
    # skryptem ~/Youtube Projects/27-11/_robocze/export_library_clips.py, master już wykadrowany na twarz
    "r2711": YT_DIR / "27-11",
    # rolki z odcinka 14 (BOM, nagrania bom3/bom4) — ten sam eksport, skrypt _robocze/odcinek14_rolki.py
    "o14": YT_DIR / "27-11",
    # rolki z odcinka o pamiątkach (03.12) — cięte z czystego mastera biblioteki ep-rezon (surówka sesji poza dyskiem),
    # skrypt _robocze/pamiatki_rolki.py
    "eprezon": YT_DIR / "27-11",
    # ch-doram-6 (13.12): master biblioteki v1 jako źródło poprawek cięć, skrypt _robocze/doram6_rolki.py
    "doram6m": YT_DIR / "27-11",
    # ep-vacuactiv (14.12): master biblioteki v1 (23.11, już z korektą koloru) jako źródło przeróbki odcinka —
    # surówki vacuactiv.mov nie ma na dysku; tools/episode_recut.py
    "vacum": YT_DIR / "27-11" / "_robocze" / "zrodla" / "ep-vacuactiv-master-v1.mp4",
    # ep-rezon (16.12, uwaga MK 01.12 „po południowej… nie kończę zdania”): master biblioteki v1 (23.11, z korektą
    # koloru) — surówki sesji nie ma na dysku; tools/episode_recut.py
    "rezonm": YT_DIR / "27-11" / "_robocze" / "zrodla" / "ep-rezon-master-v1.mp4",
    # 16.12: master ep-8-wdrozen po wstawce zdania (master_insert.py) — źródło rundy cięć episode_recut (surówki brak)
    "8wins": LIBRARY / "ep-8-wdrozen" / "master-ins.mp4",
    # ch-offers-1, ch-marpasz-2 (13–14.12): master biblioteki v1 jako źródło poprawek cięć, skrypt _robocze/master_recut.py
    "offers1m": YT_DIR / "27-11",
    "marpasz2m": YT_DIR / "27-11",  # ch-marpasz-2 (14.12), tak samo
    # AI 22 i AI 23 (nagrania 13.12, 720p): odcinki z surówki przez tools/rough_cut.py --master (19.12, decyzje MK
    # w vaulcie: marketing/content/youtube/ai-dla-przedsiebiorcow/_nagrania-2026-12-13-decyzje-ai-22-23.md)
    "ai22": YT_DIR / "nagrywki 13.12.2026" / "bez nazwy.mov",
    "ai23": YT_DIR / "nagrywki 13.12.2026" / "odcinek kolejny.mov",
}

# Kadr źródła: 1280×720, kamera statyczna, twarz w okolicy x≈700–720.
SOURCE_W, SOURCE_H = 1280, 720

# Pion z miejscem na grafikę: górne 1215 px to twarz (crop 640×720 → ×1,6875),
# dolne 705 px to wolny panel na napisy, wstawki i mockupy systemu.
# Pełnoekranowy pion (crop 405×720 → ×2,67) jest za miękki z 720p.
VERTICAL = {
    "w": 1080, "h": 1920,
    "face_crop_w": 640, "face_crop_h": 720,
    "face_h": 1215,
    "panel_color": "0x0A0A08",
}

# Środek kadru twarzy w źródle, per plik i per zakres czasu (sekundy).
# Zmierzone na klatkach kontrolnych; do zastąpienia śledzeniem twarzy.
FACE_CENTER_X = {
    "session": 720,
    "doram": 700,
    "vacuactiv": 720,
    "vibecoding": 644,
    "module-build": 674,
    "module-retake": 650,
    "om-intro": 644,
    "om-retake": 660,
    "inserts": 680,
    "dubs": 640,
    "r2711": 640,   # master z eksportu ma twarz na środku kadru
    "o14": 640,
    "eprezon": 640,
    "doram6m": 700,   # master v1 bez kadrowania — twarz jak w doram.mov
    "vacum": 720,
    "8wins": 720,   # master z wstawką — kadr jak w sesji
    "rezonm": 720,   # master v1 bez kadrowania — twarz jak w sesji
    "offers1m": 720,  # jak „session”
    "marpasz2m": 720,  # jak „session”
    "ai22": 740,   # kadr szeroki 13.12, twarz lekko w prawo
    "ai23": 630,
}


def load_words(source):
    """Płaska lista słów z transkrypcji Whispera danego źródła."""
    transcript = json.load(open(TRANSCRIPTS / f"{source}.json"))
    return [w for seg in transcript["segments"] for w in seg.get("words", [])]


def load_clips():
    """Baza klipów + składanki (compile_episode.py) — składanki żyją osobno, bo build_clips.py
    nadpisuje clips.json przy każdym przebiegu."""
    clips = json.load(open(DATA / "clips.json"))
    for name in ("compilations.json", "external-clips.json"):   # external: klipy cięte poza edl.py (rolki 27.11)
        extra = DATA / name
        clips += json.load(open(extra)) if extra.exists() else []
    # 13.12: klip przycięty na nowo poza edl.py (external) zastępuje wpis o tym samym id z clips.json —
    # ch-doram-6 cięty z mastera biblioteki, bo surówki doram.mov nie ma już na dysku
    latest = {c["id"]: c for c in clips}
    return [c for c in clips if latest[c["id"]] is c]
