"""Grafiki odcinka 14 (faza 2): HTML w stylu kanału → przezroczyste PNG 1920×1080 (Chrome headless).

Styl jak packaging/overlays w video-mentions (karta z zieloną krawędzią, Space Mono + Plus Jakarta Sans,
pigułka „AI w praktyce · w firmie”). Użycie: python3 build_graphics.py  → graphics/<name>.png
"""
import html, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "graphics"
FONTS = Path.home() / "Repo/video-mentions/projects/recording-library/packaging/brand/fonts"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ACCENT, AMBER, RED = "#2FD3A0", "#F5A623", "#D7263D"

FONT_CSS = f"""
@font-face{{font-family:'PJ';font-weight:800;src:url('file://{FONTS}/PlusJakartaSans-latin-3.woff2') format('woff2');unicode-range:U+0000-00FF,U+2000-206F,U+2190-21FF,U+2212;}}
@font-face{{font-family:'PJ';font-weight:800;src:url('file://{FONTS}/PlusJakartaSans-latin-ext-2.woff2') format('woff2');unicode-range:U+0100-02BA;}}
@font-face{{font-family:'DM';font-weight:500;src:url('file://{FONTS}/DMSans-latin-1.woff2') format('woff2');unicode-range:U+0000-00FF,U+2000-206F,U+2190-21FF;}}
@font-face{{font-family:'DM';font-weight:500;src:url('file://{FONTS}/DMSans-latin-ext-0.woff2') format('woff2');unicode-range:U+0100-02BA;}}
@font-face{{font-family:'SM';font-weight:700;src:url('file://{FONTS}/SpaceMono-Bold.ttf') format('truetype');}}
html,body{{margin:0;width:1920px;height:1080px;background:transparent;overflow:hidden}}
.pill{{display:inline-block;background:{AMBER};color:#111C18;font:700 20px 'SM',monospace;letter-spacing:.08em;
  text-transform:uppercase;padding:4px 14px;border-radius:999px}}
.kicker{{display:flex;align-items:center;gap:14px;font:700 26px 'SM',monospace;letter-spacing:.14em;text-transform:uppercase;color:{ACCENT}}}
.dot{{width:14px;height:14px;border-radius:50%;background:{ACCENT};box-shadow:0 0 18px {ACCENT}}}
.card{{position:absolute;padding:20px 34px 24px 26px;background:rgba(8,20,16,.88);border-left:8px solid {ACCENT};border-radius:8px;color:#fff}}
.text{{margin-top:8px;font:800 52px 'PJ',sans-serif;letter-spacing:-.01em;line-height:1.08}}
.sub{{margin-top:10px;font:500 30px 'DM',sans-serif;color:#cfe9df}}
em{{font-style:normal;color:{ACCENT};text-shadow:0 0 22px rgba(47,211,160,.45)}}
"""

def e(s):  # tekst z *akcentem*
    parts = html.escape(s).split("*")
    return "".join(f"<em>{p}</em>" if i % 2 else p for i, p in enumerate(parts))

def card(kicker, text, sub=None, pos="left", top=64):
    side = "left:70px" if pos == "left" else "right:70px"
    s = f'<div class="sub">{e(sub)}</div>' if sub else ""
    return f'<div class="card" style="{side};top:{top}px;max-width:1100px"><div class="kicker"><span class="dot"></span>{e(kicker)}</div><div class="text">{e(text)}</div>{s}</div>'

def lower(kicker, headline, sub):
    return (f'<div class="card" style="left:56px;bottom:64px;max-width:1150px;padding:22px 38px 26px 30px">'
            f'<span class="pill">AI w praktyce · w firmie</span><div class="kicker" style="margin-top:14px;color:{AMBER};font-size:24px">{e(kicker)}</div>'
            f'<div class="text" style="font-size:60px">{e(headline)}</div><div class="sub">{e(sub)}</div></div>')

def panel(kicker, title, items=None, quote=None, reveal=None):
    """Prawy panel 750 px (układ dzielony: kamera po lewej 1170 px).
    reveal=k: punkty od k-tego (0-based) rozmyte i przyciemnione — MK 09.12: punkt pojawia się, gdy o nim mówię."""
    body = ""
    if items:
        hide = lambda i: ";filter:blur(9px);opacity:.28" if reveal is not None and i >= reveal else ""
        rows = "".join(f'<div style="display:flex;gap:18px;align-items:center;margin-top:18px;padding:18px 22px;border-radius:12px;'
                       f'background:rgba(255,255,255,.04);border:1px solid rgba(47,211,160,.22){hide(i)}">'
                       f'<span style="flex:none;width:40px;height:40px;border-radius:50%;background:{ACCENT};color:#0b1f17;'
                       f'font:800 22px PJ;display:flex;align-items:center;justify-content:center">{i+1}</span>'
                       f'<span style="font:500 32px DM;color:#e9f6f0;line-height:1.2">{e(t)}</span></div>' for i, t in enumerate(items))
        body = f'<div class="text" style="font-size:50px;margin-top:14px">{e(title)}</div>{rows}'
    if quote:
        body = f'<div class="text" style="font-size:58px;margin-top:18px;line-height:1.12">{e(quote)}</div>'
    return (f'<div style="position:absolute;left:1170px;top:0;width:750px;height:1080px;background:#0B1D16;'
            f'background-image:linear-gradient(rgba(47,211,160,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(47,211,160,.05) 1px,transparent 1px);'
            f'background-size:48px 48px;border-left:3px solid {ACCENT};box-shadow:-10px 0 40px rgba(47,211,160,.25)"></div>'
            f'<div style="position:absolute;left:1230px;top:0;width:640px;height:1080px;display:flex;flex-direction:column;justify-content:center;color:#fff">'
            f'<div><span class="pill">AI w praktyce · w firmie</span></div><div class="kicker" style="margin-top:22px;color:{AMBER};font-size:24px">{e(kicker)}</div>{body}</div>')

def marker(text):
    return (f'<div style="position:absolute;right:60px;top:60px;max-width:760px;padding:18px 26px;background:{RED};color:#fff;'
            f'border-radius:10px;font:800 34px PJ;box-shadow:0 0 0 6px rgba(215,38,61,.35)">⚠ DO SPRAWDZENIA<div style="font:500 26px DM;margin-top:6px">{e(text)}</div></div>')

def terminal():
    return (f'<div class="card" style="left:50%;top:50%;transform:translate(-50%,-50%);text-align:left;padding:30px 44px 34px 34px">'
            f'<div class="kicker"><span class="dot"></span>Agent AI · terminal</div>'
            f'<div class="text" style="font-size:54px">{e("Prośba: zakładka *zamówień*")}<br>w karcie klienta</div>'
            f'<div class="sub">polecenie głosem, zwykłym językiem</div></div>')

def subscribe():
    return (f'<div style="position:absolute;inset:0;background:#0B1D16;background-image:linear-gradient(rgba(47,211,160,.05) 1px,transparent 1px),'
            f'linear-gradient(90deg,rgba(47,211,160,.05) 1px,transparent 1px);background-size:48px 48px;display:flex;flex-direction:column;'
            f'align-items:center;justify-content:center;color:#fff">'
            f'<span class="pill" style="font-size:24px">AI w praktyce · w firmie</span>'
            f'<div class="kicker" style="color:{AMBER};margin-top:28px">Takie konkrety?</div>'
            f'<svg width="150" height="106" viewBox="0 0 150 106" style="margin-top:40px"><rect width="150" height="106" rx="26" fill="#FF0000"/><path d="M60 30 L102 53 L60 76Z" fill="#fff"/></svg>'
            f'<div style="margin-top:34px;font:800 56px PJ">Mateusz <em>Kozłowski</em></div>'
            f'<div style="margin-top:8px;font:500 30px DM;color:#cfe9df">oszczędzaj w firmie z AI</div>'
            f'<div style="margin-top:40px;padding:22px 54px;border-radius:999px;background:#fff;color:#111;font:800 40px PJ">Subskrybuj</div></div>')

GRAPHICS = {
    "lower-case-study": lower("Case study · produkcja mebli ogrodowych", "Od *Excela klienta* do karty dla szwalni", "Dane wymyślone, proces prawdziwy"),
    "panel-problem": panel("Bez systemu", "Jak to wyglądało", items=["Zamówienie mailem: Excel albo PDF", "Przepisywanie pozycja po pozycji", "Tkaniny i gąbki liczone na kartce", "Wszystko w głowie jednej osoby"]),
    "panel-levels": panel("Katalog wyrobów", "Trzy poziomy", items=["*Zestawy* — np. komplet na ławeczkę", "*Produkty końcowe* — to, co kupuje klient", "*Półprodukty* — np. poduszka"]),
    "panel-fabric": panel("Pierwsza ważna decyzja", "", quote="Tkanina *nie wchodzi* do BOM-u. Wyrób wie tylko, ile metrów zużywa."),
    "panel-catalog-order": panel("Dlaczego tak?", "Dwa pytania", items=["Katalog: *co to za wyrób?*", "Zamówienie: *w czym i dla kogo?*", "Inaczej: 100 kopii tej samej poduszki"]),
    "panel-zip": panel("Szwalnia tnie kawałki", "", quote="Zamek: *3 × 1,40 m*, a nie 4,20 m w jednym kawałku"),
    "panel-limits": panel("Żeby nie było, że to magia", "Granice", items=["BOM to *norma*, nie faktyczne zużycie", "Zapotrzebowanie to jeszcze nie zakup ani magazyn", "5 wyrobów i jedna osoba? *Excel wystarczy*"]),
    "card-match": card("Import zamówienia", "*16/16* pozycji dopasowanych", "plik klienta po niemiecku → katalog"),
    "card-no-match": card("Inny klient", "Brak dopasowania = *dobra wiadomość*", "system nie zgaduje na siłę"),
    "card-calc": card("Kalkulator · 200 szt.", "Premium *~8 tys. zł* · inna *~5 tys. zł*", "tkanina definiuje koszt"),
    "card-labels": card("Etykiety", "*4 etykiety* na produkt + zbiorcza na paczkę"),
    "card-fields": card("Ile pól na start?", "Przewidź w *specyfikacji*, nie w migracji"),
    "card-logs": card("Logi audytu", "Każda akcja *zapisana*"),
    "card-honest": card("Uczciwie", "Kod zakładki był *przygotowany wcześniej*", "tu agent go tylko włącza w demie", pos="left", top=64),
    "card-honest-small": card("Przypomnienie", "Zakładka przygotowana *przed nagraniem*", pos="left"),
    # 10.12 MK v2j [20:00]: zamiast „było przygotowane” — skok w czasie
    "card-later": card("Skok w czasie", "*10 minut* później", pos="left"),
    "card-tab-result": card("Karta klienta · nowa zakładka", "*Zamówienia i produkty*", "30 / 90 dni / 12 miesięcy · dostęp wg ról"),
    "card-ciekawa": card("Teraz najciekawsze", "Zakładka, której *nie było*"),
    "marker-23": marker("Prompter: „23 zł”, na ekranie poduszka kosztuje 7,53 zł — zdecyduj przed publikacją"),
    "terminal": terminal(),
    # 09.12 rytm: terminal rozmyty 1966–2049 → plansze z tym, co MK mówi (zamiast 60 s rozmycia)
    "term-ask": card("Polecenie dla agenta", "Czy wiesz, *co trzeba zrobić*?", "jeśli nie masz pytań — zacznij programować"),
    "term-data": card("Agent AI", "Dane są *już połączone*", "zostaje wyświetlenie i nowa zakładka w karcie klienta"),
    "term-voice": card("Agent AI", "Zadanie *dyktuję głosem*", "Whisper Flow → agent w terminalu"),
    "term-work": card("Agent AI", "Agent czyta moduły i *zaczyna pracę*", "produkty, BOM, karta klienta"),
    "subscribe": subscribe(),
}

CHAPTER_CARDS = {  # napis z nazwą rozdziału (lewy górny róg, 3,5 s)
    "ch-materials": ("Rozdział", "Materiały: filtry i *perspektywy*"),
    "ch-fabrics": ("Rozdział", "*Tkaniny* i ceny za metr"),
    "ch-product": ("Rozdział", "Poduszka: *BOM* na 1 sztukę"),
    "ch-final": ("Rozdział", "Produkt *końcowy*"),
    "ch-import": ("Rozdział", "Import Excela *klienta*"),
    "ch-demand": ("Rozdział", "*Zapotrzebowanie* produkcji"),
    "ch-order": ("Rozdział", "Zamówienie i *karta produkcyjna*"),
    "ch-om": ("Rozdział", "Co daje Open Mercato *od ręki*"),
}
# decyzja MK 3 (premiera.md): napis przy [1:24] — przygotowany, wchodzi tylko z episode14_plan.NOTE_OM = True
GRAPHICS["card-om-note"] = card("Model z wdrożenia", "Odtworzony jako moduł na *Open Mercato*", "dane wymyślone, proces prawdziwy")
for k, (a, b) in CHAPTER_CARDS.items():
    GRAPHICS[k] = card(a, b)

# Odsłanianie punkt po punkcie (MK 09.12, uwaga 457f6f3702): stany panelu <nazwa>-r<k> — k punktów ostrych, reszta rozmyta.
# Kolejność punktów = kolejność w mowie (panel-levels: MK mówi półprodukty → produkty końcowe → zestawy).
REVEAL = {
    "panel-problem": ("Bez systemu", "Jak to wyglądało", ["Zamówienie mailem: Excel albo PDF", "Przepisywanie pozycja po pozycji", "Tkaniny i gąbki liczone na kartce", "Wszystko w głowie jednej osoby"]),
    "panel-levels": ("Katalog wyrobów", "Trzy poziomy", ["*Półprodukty* — np. poduszka", "*Produkty końcowe* — to, co kupuje klient", "*Zestawy* — np. komplet na ławeczkę"]),
    "panel-catalog-order": ("Dlaczego tak?", "Dwa pytania", ["Katalog: *co to za wyrób?*", "Zamówienie: *w czym i dla kogo?*", "Inaczej: 100 kopii tej samej poduszki"]),
    "panel-limits": ("Żeby nie było, że to magia", "Granice", ["BOM to *norma*, nie faktyczne zużycie", "Zapotrzebowanie to jeszcze nie zakup ani magazyn", "5 wyrobów i jedna osoba? *Excel wystarczy*"]),
}
def pile_grid(label, count, foot):
    """Panel z rolki B1 (mockup pile_grid): 100 kopii tej samej poduszki, różnią się tylko kolorem."""
    import colorsys
    tiles = "".join(
        f'<div style="width:46px;height:46px;border-radius:9px;background:hsl({(i * 37) % 360},{45 + (i * 7) % 30}%,{42 + (i * 11) % 20}%);'
        f'box-shadow:inset 0 0 0 3px rgba(255,255,255,.18),inset 0 -6px 10px rgba(0,0,0,.25)"></div>' for i in range(count))
    grid = f'<div style="display:grid;grid-template-columns:repeat(10,46px);gap:10px;margin-top:22px">{tiles}</div>'
    return panel("Dlaczego tak?", "", quote=None).replace("</div></div>", "", 0) + \
        (f'<div style="position:absolute;left:1230px;top:0;width:640px;height:1080px;display:flex;flex-direction:column;justify-content:center;color:#fff">'
         f'<div class="text" style="font-size:46px">{e(label)} <em>×{count}</em></div>{grid}'
         f'<div class="sub" style="margin-top:22px">{e(foot)}</div></div>')


GRAPHICS["panel-100-kopii"] = (
    f'<div style="position:absolute;left:1170px;top:0;width:750px;height:1080px;background:#0B1D16;'
    f'background-image:linear-gradient(rgba(47,211,160,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(47,211,160,.05) 1px,transparent 1px);'
    f'background-size:48px 48px;border-left:3px solid {ACCENT};box-shadow:-10px 0 40px rgba(47,211,160,.25)"></div>'
    + pile_grid("Poduszka 45×45", 100, "ta sama poduszka, różni się tylko kolorem").split("</div></div>", 1)[-1] if False else
    f'<div style="position:absolute;left:1170px;top:0;width:750px;height:1080px;background:#0B1D16;'
    f'background-image:linear-gradient(rgba(47,211,160,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(47,211,160,.05) 1px,transparent 1px);'
    f'background-size:48px 48px;border-left:3px solid {ACCENT};box-shadow:-10px 0 40px rgba(47,211,160,.25)"></div>'
    f'<div style="position:absolute;left:1230px;top:0;width:640px;height:1080px;display:flex;flex-direction:column;justify-content:center;color:#fff">'
    f'<div><span class="pill">AI w praktyce · w firmie</span></div>'
    f'<div class="kicker" style="margin-top:22px;color:{AMBER};font-size:24px">Po miesiącu w katalogu</div>'
    f'<div class="text" style="font-size:46px">Poduszka 45×45 <em>×100</em></div>'
    f'<div style="display:grid;grid-template-columns:repeat(10,46px);gap:10px;margin-top:22px">'
    + "".join(f'<div style="width:46px;height:46px;border-radius:9px;background:hsl({(i * 37) % 360},{45 + (i * 7) % 30}%,{42 + (i * 11) % 20}%);'
              f'box-shadow:inset 0 0 0 3px rgba(255,255,255,.18)"></div>' for i in range(100))
    + f'</div><div class="sub" style="margin-top:22px">ta sama poduszka, różni się tylko kolorem</div></div>')

# karty z rolek tego samego materiału (MK 09.12: odcinek ma mieć co najmniej efekty z rolki)
GRAPHICS["card-question"] = card("Pytanie", "Ile metrów tkaniny *na to zamówienie?*")                                  # B2 kinetic
GRAPHICS["card-no-guess"] = card("System nie zgaduje na siłę", "Decyzja *zostaje u człowieka*")                          # B2 kinetic
GRAPHICS["card-three-six"] = card("Ile pól na start?", "Na początku trzy? *Rozbudujesz do sześciu.*")                    # B3 kinetic
GRAPHICS["card-key"] = card("Kluczowe", "Jak najwięcej informacji *przed* budową")                                         # B3 beat
GRAPHICS["card-limit"] = card("Ale", "Znajdź *granicę* — nie projektuj ponad normę")                                      # B3 beat

for name, (kicker, title, items) in REVEAL.items():
    GRAPHICS[name] = panel(kicker, title, items=items)
    for k in range(len(items)):
        GRAPHICS[f"{name}-r{k}"] = panel(kicker, title, items=items, reveal=k)

def main():
    import sys
    OUT.mkdir(exist_ok=True)
    only = sys.argv[1:]
    for name, body in GRAPHICS.items():
        if only and not any(name.startswith(o) for o in only):
            continue
        h = OUT / f"{name}.html"
        h.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{FONT_CSS}</style></head><body>{body}</body></html>')
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        "--window-size=1920,1080", "--virtual-time-budget=1500", f"--screenshot={OUT / (name + '.png')}", h.as_uri()],
                       check=True, capture_output=True)
        print("✓", name)

if __name__ == "__main__":
    main()
