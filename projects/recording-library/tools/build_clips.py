#!/usr/bin/env python3
"""edl.py + transkrypcje → data/clips.json (baza klipów) + data/catalog.md (ranking).

Granice przedziałów dociągane są do słów z Whispera: przed pierwszym słowem
zostaje oddech, po ostatnim — wybrzmienie, ale nigdy nie wchodzimy na sąsiednie
słowo (to byłby kawałek wyciętej powtórki).

  python3 tools/build_clips.py
"""
import json

import edl
from fillers import filler_spans, subtract
from sound_edges import snap_clip_edges
from sources import DATA, SOURCES, load_words

PAD_HEAD = 0.35      # oddech przed pierwszym słowem klipu
PAD_SPLICE = 0.18    # na sklejce między dublami
PAD_TAIL = 0.80      # wybrzmienie po ostatnim słowie klipu
GUARD = 0.04         # minimalny odstęp od słowa, które ma NIE wejść


def snap(words, ranges, source):
    """Przedziały [od, do) → przedziały dociągnięte do słów + tekst."""
    resolved, text = [], []
    for index, entry in enumerate(ranges):
        a, b = entry[0], entry[1]
        # (od, do, dokładny_start, dokładny_koniec) — granica zmierzona ciszą w sygnale,
        # gdy czasy słów Whispera są przesunięte (None = dociągnij do słów jak zwykle)
        exact_start, exact_end = (entry[2], entry[3]) if len(entry) == 4 else (None, None)
        inside = [i for i, w in enumerate(words) if a - 0.05 <= w["start"] < b]
        if exact_start is not None:
            inside = [i for i in inside if words[i]["end"] > exact_start] or inside
        if not inside:
            raise SystemExit(f"pusty przedział {a}–{b}")
        first, last = inside[0], inside[-1]
        head = PAD_HEAD if index == 0 else PAD_SPLICE
        tail = PAD_TAIL if index == len(ranges) - 1 else PAD_SPLICE
        start = words[first]["start"] - head
        end = words[last]["end"] + tail
        if first > 0:
            start = max(start, words[first - 1]["end"] + GUARD)
        if last + 1 < len(words):
            end = min(end, words[last + 1]["start"] - GUARD)
        start = exact_start if exact_start is not None else start
        end = exact_end if exact_end is not None else end
        # „yyy” i milczenie wycinamy po SYGNALE, nie po lukach między słowami: czasy
        # Whispera bywają przesunięte o pół sekundy, a cięcie po nich urywało słowa.
        # Słowa służą tylko jako ochrona (fillers.cuts_into_word). Ostatnie wybrzmienie
        # klipu zostaje — pod nim wchodzi plansza końcowa.
        parts = [[round(max(0.0, start), 3), round(end, 3)]]
        spans = [s for s in filler_spans(source, parts[0][0], parts[-1][1], words[first:last + 1]) if s[1] < end - 0.3]
        resolved.extend(subtract(parts, spans))
        text.append(" ".join(w["word"].strip() for w in words[first:last + 1]))
    return resolved, text


def placement(kind, brand, block, duration):
    """Gdzie klip ma sens — wynika z rodzaju, marki i długości."""
    uses = []
    if kind == "episode":
        return ["youtube-16x9"]
    if brand == "aislupsk":
        uses.append("aislupsk-listopad")
    if block in ("city", "production", "ceo-agent"):
        uses.append("meta-ads")
    if kind in ("ad", "chapter"):
        uses.append("reels-organic")
    if duration > 60:
        uses.append("needs-cutdown")
    return uses


def priority(hook, delivery):
    score = hook * 2 + delivery          # hook waży podwójnie: decyduje o 3 pierwszych sekundach
    return score, "A" if score >= 13 else "B" if score >= 11 else "C"


def main():
    used = {e["source"] for e in edl.CHAPTERS + edl.EPISODES + edl.RAW} | {"session"}
    words = {s: load_words(s) for s in used}
    clips = []

    previous = {c["id"]: c for c in json.load(open(DATA / "clips.json"))} if (DATA / "clips.json").exists() else {}

    def add(entry, kind, source, clip_id):
        if not SOURCES[source].exists() and clip_id in previous:
            # 08.12: bez surówki na tej maszynie filler_spans nie widzi sygnału i cięcia „yyy” znikały z zakresów
            # (74 klipy sesji 8.10 / Doram / Vacuactiv spłaszczone do jednego zakresu) — zostaje poprzedni wpis
            clips.append(previous[clip_id])
            return
        ranges, text = snap(words[source], entry["ranges"], source)
        tail_pad = 0.0
        if kind in ("ad", "chapter"):
            # 08.12: krawędzie wg dźwięku (sound_edges) — ręcznie zmierzony koniec (4-elementowy zakres) zostaje
            following = [w["start"] for w in words[source] if w["start"] >= ranges[-1][1] - 0.05]
            ranges, tail_pad = snap_clip_edges(source, ranges, keep_end=len(entry["ranges"][-1]) == 4 and entry["ranges"][-1][3] is not None,
                                               next_start=min(following) if following else None)
            if len(entry["ranges"][-1]) == 4 and entry["ranges"][-1][3] is not None:
                tail_pad = 0.3                                        # ręczny koniec w ciszy — dogranie do pełnych 0,3 s+
        duration = round(sum(b - a for a, b in ranges) + tail_pad, 2)
        score, prio = priority(entry["hook"], entry["delivery"])
        brand = entry.get("brand", "flowbiz")
        clips.append({
            "id": clip_id, "kind": kind, "source": source,
            "n": entry.get("n"), "code": entry.get("code"), "block": entry.get("block"),
            "parent": entry.get("parent"), "client": entry.get("client"),
            "title": entry["title"], "brand": brand,
            "ranges": ranges, "start": ranges[0][0], "end": ranges[-1][1],
            "duration": duration, "splices": len(ranges) - 1,
            **({"tail_pad": tail_pad} if tail_pad else {}),
            "hook_line": " ".join(text[0].split()[:14]),
            "transcript": " ".join(text),
            "scores": {"hook": entry["hook"], "delivery": entry["delivery"], "total": score},
            "priority": prio, "cta": entry.get("cta"),
            "uses": placement(kind, brand, entry.get("block"), duration),
            "notes": entry.get("notes", ""),
            **({"caption_words": entry["caption_words"]} if entry.get("caption_words") else {}),
        })

    for ad in edl.ADS:
        add(ad, "ad", "session", f"ad-{ad['n']:02d}-{ad['code'].lower()}")
    for chapter in edl.CHAPTERS:
        add(chapter, "chapter", chapter["source"], chapter["id"])
    for episode in edl.EPISODES:
        add(episode, "episode", episode["source"], episode["id"])
    for raw in edl.RAW:
        add(raw, "raw", raw["source"], raw["id"])

    json.dump(clips, open(DATA / "clips.json", "w"), ensure_ascii=False, indent=1)
    write_catalog(clips)
    print(f"{len(clips)} klipów → data/clips.json, data/catalog.md")


def write_catalog(clips):
    lines = ["# Katalog klipów — sesja 8.10.2026", "",
             "Generowany przez `tools/build_clips.py` z `tools/edl.py`. Nie edytuj ręcznie.", "",
             "Ranking: `hook × 2 + delivery` (max 15). A ≥ 13, B ≥ 11. Oceny redakcyjne — "
             "do zweryfikowania predyktorem przed wydaniem budżetu.", ""]

    def table(title, rows, columns):
        lines.extend([f"## {title}", "", "| " + " | ".join(c[0] for c in columns) + " |",
                      "|" + "---|" * len(columns)])
        for c in rows:
            lines.append("| " + " | ".join(str(f(c)) for _, f in columns) + " |")
        lines.append("")

    ranked = lambda kind: sorted((c for c in clips if c["kind"] == kind),
                                 key=lambda c: (-c["scores"]["total"], c["duration"]))
    base = [("#", lambda c: c["priority"]), ("pkt", lambda c: c["scores"]["total"]),
            ("id", lambda c: f"`{c['id']}`"), ("tytuł", lambda c: c["title"]),
            ("s", lambda c: round(c["duration"])),
            ("hook (pierwsze słowa)", lambda c: c["hook_line"])]
    table("Reklamy i rolki z promptera — ranking", ranked("ad"),
          base[:4] + [("marka", lambda c: c["brand"]), base[4], ("cta", lambda c: c["cta"]),
                      ("sklejki", lambda c: c["splices"]),
                      ("gdzie", lambda c: ", ".join(c["uses"])), base[5]])
    aislupsk = [c for c in ranked("ad") + ranked("chapter") + ranked("raw") if c["brand"] == "aislupsk"]
    table("Kampania AI Słupsk (listopad) — materiał", aislupsk, base[:5])
    table("Rozdziały case study — kandydaci na rolki", ranked("chapter"),
          base[:4] + [("odcinek", lambda c: c["parent"]), base[4], base[5]])
    table("Pełne odcinki (YouTube 16:9)", ranked("episode"),
          [("id", lambda c: f"`{c['id']}`"), ("klient (wewn.)", lambda c: c["client"]),
           ("tytuł", lambda c: c["title"]), ("min", lambda c: round(c["duration"] / 60, 1)),
           ("o czym", lambda c: c["notes"])])
    table("Uwagi do poszczególnych klipów", [c for c in clips if c["notes"]],
          [("id", lambda c: f"`{c['id']}`"), ("uwaga", lambda c: c["notes"])])
    (DATA / "catalog.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
