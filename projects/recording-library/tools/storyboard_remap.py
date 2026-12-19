#!/usr/bin/env python3
"""Przeliczenie liczbowych czasów storyboardu po zmianie cięć mastera (rough_cut.py --master).

Storyboard odcinka z surówki ma czasy w sekundach osi mastera. Każda poprawka cięć (wycięty wypełniacz,
przesunięta krawędź) przesuwa wszystko za nią. Przeliczenie idzie przez źródło:

  stara oś → zakres starej mapy, który ZACZYNA SIĘ przed czasem → sekunda źródła → zakres NOWEJ mapy z tą sekundą

  python3 tools/storyboard_remap.py <stara mapa.json> <storyboard.json> [--map build/library/<id>/mapa.json]

19.12 (ep-ai-22): pierwsza wersja szła po nowej mapie po kolei i zwracała pierwszy zakres „za” sekundą źródła. Zakresy
źródła nie idą jednak po kolei (zajawka i wtrącenia z dalszych minut stoją wcześniej), więc 30 plansz spadło na jedną
chwilę (308,9 s) i tak poszło do renderu. Do tego czas równy końcowi zakresu trafiał w skrócony koniec poprzedniego
zakresu i plansza rozdziału zostawała w starym miejscu.
"""
import argparse
import json
from pathlib import Path


def starts(ranges):
    acc, out = 0.0, []
    for a, b in ranges:
        out.append(acc)
        acc += b - a
    return out


def to_source(t, ranges):
    """sekunda źródła dla czasu osi; czas na granicy należy do zakresu, który się tam ZACZYNA"""
    for (a, b), s0 in zip(ranges, starts(ranges)):
        if t < s0 + (b - a) - 1e-6:
            return a + max(0.0, t - s0)
    return ranges[-1][1]


def remap_time(t, old, new):
    s = to_source(t, old)
    new_starts = starts(new)
    inside = [ns + (s - a) for (a, b), ns in zip(new, new_starts) if a - 1e-6 <= s <= b + 1e-6]
    if inside:
        return round(min(inside, key=lambda x: abs(x - t)), 2)
    # tuż za końcem zakresu (koniec dociągnięty do pełnej klatki, ≤ 50 ms) → koniec tego zakresu
    near_end = [ns + (b - a) for (a, b), ns in zip(new, new_starts) if 0 < s - b <= 0.05]
    if near_end:
        return round(near_end[0], 2)
    # sekunda źródła wycięta → początek zakresu, który zaczyna się najbliżej po niej (w źródle do 20 s)
    after = [(a - s, ns) for (a, b), ns in zip(new, new_starts) if 0 < a - s < 20]
    if after:
        return round(min(after)[1], 2)
    raise ValueError(f"czas {t:.2f} s (źródło {s:.2f} s) nie ma odpowiednika w nowej mapie — sprawdź ręcznie")


def remap_board(board, old, new):
    moved = 0
    for ev in board["events"]:
        for key in ("at", "until"):
            if isinstance(ev.get(key), (int, float)):
                value = remap_time(ev[key], old, new)
                moved += abs(value - ev[key]) > 0.005
                ev[key] = value
        for sub in ("items", "messages"):
            for item in ev.get(sub) or []:
                if isinstance(item, dict) and isinstance(item.get("at"), (int, float)):
                    value = remap_time(item["at"], old, new)
                    moved += abs(value - item["at"]) > 0.005
                    item["at"] = value
    return moved


def main():
    ap = argparse.ArgumentParser(description="Przelicz czasy storyboardu ze starej mapy mastera na nową.")
    ap.add_argument("old_map")
    ap.add_argument("storyboard")
    ap.add_argument("--map", help="nowa mapa (domyślnie build/library/<clip>/mapa.json)")
    a = ap.parse_args()
    board = json.load(open(a.storyboard))
    new_map = a.map or Path(__file__).resolve().parent.parent / "build" / "library" / board["clip"] / "mapa.json"
    old = json.load(open(a.old_map))["ranges"]
    new = json.load(open(new_map))["ranges"]
    moved = remap_board(board, old, new)
    Path(a.storyboard).write_text(json.dumps(board, ensure_ascii=False, indent=1) + "\n")
    print(f"{a.storyboard}: przesunięte czasy {moved}")


if __name__ == "__main__":
    main()
