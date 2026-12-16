# video-mentions — zasady dla agentów

## Git: commit i push prosto na main, bez PR (decyzja MK 16.12)

MK 16.12: „Studio nie musi żadnych PR-ek wystawiać. Tam też zezwól na komitowanie i pushowanie bez zgody.” Dotyczy też tego repo. ADR w vaulcie: `ai/decisions/2026-12-16-studio-i-wideo-push-na-main.md`.

- **Nie otwierasz PR-ów i nie pytasz MK.** Po skończonej jednostce pracy: commit i `git push origin HEAD:main`.
- **Bramka zamiast PR, przed każdym pushem:** testy narzędzi `python3.13 -m unittest discover -s projects/recording-library/tools -p 'test_*.py'` (pliki `test_*.py`) muszą być zielone. Gdy zmieniasz film, plik musi przejść bramki montażu B0–B5 (skill `montaz-wideo`).
- **Po pushu:** jeśli zmiana dotyka eksportu do Studia, sprawdź, że Studio odpowiada (`curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:4318/` = 200) i że film/karta jest widoczna.
- **Commituj tylko swoje pliki** (nigdy `git add -A`, szczególnie w głównym folderze `~/Repo/video-mentions`). Surówek i renderów nie wrzucasz do gita.
- **Jeden worktree montażu:** `~/orca/workspaces/video-mentions/cmo-produkcja-wideo` (ADR `ai/decisions/2026-12-16-wideo-jeden-worktree-retencja.md`), retencja wersji ze Studiem.
