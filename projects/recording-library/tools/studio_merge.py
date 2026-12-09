"""Scalanie spisu Studia (studio-manifest-v2.json) zamiast nadpisywania — wiersz 34, 05.12.2026.

Spis jest jeden dla wszystkich gałęzi i worktree (~/Media/flowbiz-wideo), a każdy worktree zna tylko swoje klipy.
Eksport z worktree `rolki-odcinek14` zbił spis do 0 filmów (02.12), render w `rolki-pamiatki` do 2 (03.12), a eksport
z `cerith` wyrzucił rolki o14 i cofnął ręczne poprawki mastera ep-rezon. Dlatego eksport tylko DOPISUJE i PODMIENIA:

- karta, wariant albo format, którego ten eksport nie zna, zostaje z poprzedniego spisu (cudza praca);
- to, co ten eksport zbudował, podmienia poprzednią wersję (świeży render, ocena, hook);
- znika tylko to, czego plik już nie ma w folderze wspólnym, albo co Mateusz odrzucił w Studiu;
- ręczne poprawki mastera (`master1440`: czas, podgląd, miniatura, rozdziały, wstawki) i wybrany `primary` karty
  przeżywają eksport.
"""

# pola formatu master1440 ustawiane ręcznie (pamięć yt/studio-podmiana-mastera-odcinka) — wygrywa poprzedni spis
MASTER_MANUAL_FIELDS = ("duration", "preview", "thumb", "chapters", "inserts")


def _merge_format(previous, fresh):
    if fresh["format"] != "master1440":
        return fresh
    merged = dict(fresh)
    for field in MASTER_MANUAL_FIELDS:
        if previous.get(field) not in (None, "", []):
            merged[field] = previous[field]
    return merged


def _merge_variant(previous, fresh):
    old = {f["format"]: f for f in previous.get("formats", [])}
    formats = [_merge_format(old[f["format"]], f) if f["format"] in old else f for f in fresh.get("formats", [])]
    known = {f["format"] for f in formats}
    formats += [f for f in previous.get("formats", []) if f["format"] not in known]   # format z innego worktree
    return dict(fresh, formats=formats)


def _merge_card(previous, fresh):
    old = {v["id"]: v for v in previous.get("variants", [])}
    variants = [_merge_variant(old[v["id"]], v) if v["id"] in old else v for v in fresh.get("variants", [])]
    known = {v["id"] for v in variants}
    variants += [v for v in previous.get("variants", []) if v["id"] not in known]
    card = dict(fresh, variants=variants)
    if previous.get("primary"):
        card["primary"] = previous["primary"]
    return card


def _prune(card, file_exists, rejected):
    """Bez odrzuconych wariantów i formatów, których pliku już nie ma; None, gdy z karty nic nie zostało."""
    if card["id"] in rejected:
        return None
    variants = []
    for variant in card.get("variants", []):
        if variant["id"] in rejected:
            continue
        formats = [f for f in variant.get("formats", []) if file_exists(f["file"])]
        if formats:
            variants.append(dict(variant, formats=formats))
    if not variants:
        return None
    primary = card.get("primary") or {}
    target = next((v for v in variants if v["id"] == primary.get("variant")), None)
    if not target or not any(f["format"] == primary.get("format") for f in target["formats"]):
        base = next((v for v in variants if v["id"] == card["id"]), variants[0])
        primary = {"variant": base["id"], "format": base["formats"][0]["format"]}
    return dict(card, variants=variants, primary=primary)


def merge_cards(previous, fresh, file_exists, rejected=frozenset()):
    """Karty poprzedniego spisu + karty tego eksportu. `file_exists(ścieżka względna wobec root)` → bool."""
    by_id = {card["id"]: card for card in fresh}
    merged = [_merge_card(card, by_id.pop(card["id"])) if card["id"] in by_id else card for card in previous]
    merged += list(by_id.values())   # nowe karty na końcu, w kolejności eksportu
    return [card for card in (_prune(c, file_exists, rejected) for c in merged) if card]
