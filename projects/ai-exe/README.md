# ai-exe — seria explainerów AI.EXE (robocza nazwa)

Shorty 9:16, 30–45 s, jedno pojęcie, schemat składający się na oczach widza. Styl C2 „Pulpit” (cmo, 12.12.2026).
Robione kodem w HyperFrames: bez montażu nagrań, bez kredytów na odcinek.

Koncepcja, kolejka tematów i 10 pomysłów pod asystent-ai.pl: [`ai/2026-12-12-koncepcja-ai-exe-i-shorty-asystent-ai.md`](ai/2026-12-12-koncepcja-ai-exe-i-shorty-asystent-ai.md).
Decyzje techniczne: [`ai/decisions/2026-12-12-ai-exe-styl-pulpit-hyperframes.md`](ai/decisions/2026-12-12-ai-exe-styl-pulpit-hyperframes.md).

## Połączenia z repo

| Skąd / dokąd | Co |
|---|---|
| vault-ops `marketing/plans/2026-12-12-plan-higgsfield.md` | brief 4 i tor 7 (zlecenie) |
| vault-ops `marketing/content/youtube/_abc-ai/` | styl C2 i nazwa |
| vault-ops `marketing/content/research/2026-12-12-problemy-klientow-per-branza.md` | sceny i liczby |
| `projects/youtube/Animation flowbiz youtube/sfx/` | dźwięki (kopie w `compositions/sfx/`) |

## Struktura

```
ai-exe/
├── ai/                      koncepcja i ADR
├── assets/style-frames/     kadr stylu z Higgsfielda (1 kr, próba)
├── compositions/            projekt HyperFrames: index.html + fonts/ + sfx/
├── build/                   rendery i klatki — poza gitem
└── final/                   obejrzane wersje z datą w nazwie
```

## Render

```bash
cd projects/ai-exe/compositions
export PATH=$HOME/.nvm/versions/node/v22.22.2/bin:$PATH   # HyperFrames wymaga Node 22
npx --yes hyperframes@0.8.145 check .
npx --yes hyperframes@0.8.145 render . --fps 30 --quality high -o ../build/ai-exe-probka-01.mp4
```

Fonty: Inter Display / Inter (OFL), VT323 (OFL, `fonts/OFL-VT323.txt`), JetBrains Mono (OFL).
