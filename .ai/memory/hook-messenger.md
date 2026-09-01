---
name: hook-messenger
description: Otwarcie spotu rozmową na telefonie daje ból i ruch w klatce zerowej naraz; cztery pułapki układu i wariant „-chat" do użycia jako ujęcie
metadata:
  type: reference
---

Trzeci format otwarcia obok narracyjnego i POV: **rozmowa w komunikatorze na
pełnym kadrze**. Widz czyta cudzą wiadomość, zanim zorientuje się, że to
reklama. Generator: `projects/adresflow/tools/messenger.py`, warianty w słowniku
`CHATS` (nowy hook = trzy linijki, zero kredytów).

Format trafia w oba czynniki, które podnoszą zmierzony `hook_score`
([[copy-i-hook]]): **ból** niesie ostatnia wiadomość rozmówcy, a **ruch w klatce
zerowej** — pulsujące kropki „pisze…". Pierwsza wiadomość musi być widoczna od
razu; przy pustym komunikatorze przez pół sekundy hook przepada.

**Cztery rzeczy, które trzeba ustawić, i żadna nie jest oczywista:**

1. **Czat zaczyna się od 200 px, nie od 0.** Para pigułek brandowych (eyebrow +
   znak marki) sięga ok. 190 px i siada dokładnie na nagłówku rozmowy — oba
   wychodzą nieczytelne. Przy okazji hook puszczany bez lektora zyskuje u góry
   pasek tła marki, który czyta się jak ramka telefonu.
2. **Dolny odstęp czatu to 190 px, nie 34 px.** Dolne ~15 % kadru (od 1632 px)
   zasłania interfejs Reels i TikToka, a to właśnie OSTATNIA wiadomość niesie ból.
3. **Plansza-pointa gasi czat do zera, zamiast go przyciemniać.** Półprzezroczysta
   warstwa nad rozmową daje `text_occluded` na każdej chmurce plus zgłoszenia
   kontrastu na tekście, którego nikt nie czyta. Wygląda tak samo, przechodzi bramkę.
4. **Jasny awatar nie przechodzi kontrastu** — 2,18:1 na pasku `#f6f5f3` przy
   wymaganych 3:1. Ciemniejszy gradient (`#7c8790 → #5d6a73`) załatwia sprawę.

**Dwa pliki na wariant, bo są dwa zastosowania.** Pełny (7,2 s, z planszą) to
samodzielny hook. `-chat` (ucięty przed planszą, 5,25 s) to UJĘCIE do `story.py`:
plansza w środku spotu byłaby drugą warstwą tekstu obok napisów lektora, a poza
tym `build_video()` dopasowuje ujęcie do przypisanych mu fraz — pełne 7,2 s
wychodziło ściśnięte 2,8× i wiadomości przelatywały nieczytelnie (próg to ok. 2×).

**To inscenizacja i ma nią zostać.** Bez nazwiska, bez nazwy komunikatora, bez
zdania brzmiącego jak opinia konkretnego klienta. Dramatyzacja typowej sytuacji
jest w reklamie w porządku; spreparowana referencja nie jest. Sam ekran nie jest
treścią AI (to HTML), więc do `AI_MAP` wchodzi tylko z powodu pozostałych ujęć
spotu — patrz [[oznaczanie-tresci-ai]].

**Why:** format wygląda na banalny („przecież to zrzut ekranu"), a cztery rzeczy
wyżej wychodzą dopiero na gotowym spocie: dwie łapie bramka, jedną dopiero
podgląd w telefonie, a czwartą dopiero odsłuch z lektorem.

**How to apply:** nowy wariant dopisz do `CHATS`, potem
`python3 tools/messenger.py --all`. Wpięcie do spotu przez `SHOTS["ekran-wa"]`
w `story.py`. Decyzja:
`projects/adresflow/ai/decisions/2026-09-01-kampania-cale-studio-ai.md`.
Transformacje: [[morf-z-pary-zdjec]], ekrany HTML: [[ekran-produktu-hyperframes]].
