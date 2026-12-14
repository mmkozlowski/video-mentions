#!/usr/bin/env python3
"""Transkrypcja Whispera (JSON z word timestamps) → words.json biblioteki, bez halucynacji za końcem nagrania
(słowa startujące w ostatnich 0,3 s mastera Whisper dopisuje z niczego).

  python3 tools/master_words.py <whisper.json> <master.mp4> <words.json>
"""
import json
import subprocess
import sys

src, master, out = sys.argv[1:4]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", master],
                           capture_output=True, text=True).stdout)
words = [{"word": x["word"].strip(), "start": round(x["start"], 2), "end": round(x["end"], 2)}
         for s in json.load(open(src))["segments"] for x in s.get("words", [])]
tail = [x for x in words if x["start"] > dur - 0.3]
words = [x for x in words if x["start"] <= dur - 0.3]
json.dump(words, open(out, "w"), ensure_ascii=False, indent=0)
print("words", len(words), "ucięte za końcem:", [x["word"] for x in tail])
