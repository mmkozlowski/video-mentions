---
name: retencja-kasuje-wstawki-z-worktree
description: Niedzielna retencja (04:30) usuwa z final/samples worktree kopie identyczne ze Studiem — także wstawki ins-*, których potrzebuje assemble_episode
metadata:
  type: project
---

`media_retention.py` (launchd, niedziela 04:30, reguła `worktree-dup`) kasuje z `final/samples` worktree każdy plik,
którego rozmiar zgadza się z bieżącym plikiem albo wersją we wspólnym folderze Studia. 20.12.2026 zniknęły tak
`ins-mid`, `ins-outro`, `ins-yt-sub` i `assemble_episode` padł na `ffprobe` w połowie rundy odcinka 23.

**Why:** retencja traktuje worktree jako miejsce na rendery robocze, a wstawki to klocki, które składanie czyta lokalnie.

**How to apply:** od 20.12 `assemble_episode.insert_file()` bierze wstawkę ze wspólnego folderu, gdy w worktree jej
nie ma (test `tools/test_assemble_insert_file.py`). Inne narzędzia czytające `final/samples/ins-*` (assemble_short,
gagi) mogą mieć ten sam problem — przy błędzie „No such file” w niedzielę rano sprawdź `~/Media/flowbiz-wideo/retention-log.jsonl`.
Długie łańcuchy renderów w tle nie powinny wypadać na 04:30 w niedzielę. Powiązane: [[master-vfr-dryf-osi]].
