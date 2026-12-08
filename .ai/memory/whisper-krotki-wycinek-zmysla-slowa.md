---
name: whisper-krotki-wycinek-zmysla-slowa
description: Transkrypcja krótkiego wycinka (< 2 s) albo okna zaczętego w środku słowa dopisuje słowa z domysłu — nie dowód na urwanie ani powtórkę
type: feedback
---
Whisper turbo na wycinku < 2 s albo na oknie, które zaczyna się w środku słowa, **zmyśla**: „Dzięki za oglądanie”,
„Zaliliście? Dlaczego” na samym „Dlaczego”, „Darmowy jest… darmowy jest” na granicy okna (08.12, a7, p1).

**Why:** 08.12 jedna „poprawka” startu a7 (42,98) wyglądała na dobrą wg transkrypcji, a naprawdę wciągała ogon
„ustaliliście?”; dopiero obwiednia + transkrypcja dłuższego kontekstu (41,5–42,95 vs 41,5–43,58) pokazała, gdzie
kończy się słowo. W qa_review okna 8 s cięte na sztywno dawały fałszywe „powtórki”.

**How to apply:** granicę słowa ustalaj obwiednią RMS, a transkrypcją sprawdzaj **porównanie dwóch dłuższych okien**
(kontekst + do kandydata vs kontekst + za kandydata). Okna transkrypcji tnij w najdłuższej przerwie między słowami.
Przy fałszywym starcie transkrybuj od kandydata do końca zdania — z podpowiedzią wypełniaczy i bez. [[korekta-znaczeniowa-transkryptu]]
