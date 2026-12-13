#!/bin/bash
# Kadry startowe v3 rolki „System z klocków 2027": firma jako makieta 3D (chaos → porządek)
# i moduły Open Mercato jako klocki z ikonami. GPT Image przez Codex (image_gen), 0 kredytów Higgsfield.
# TREŚĆ GENEROWANA AI → rolka z nimi wymaga oznaczenia (art. 50 ust. 4 AI Act).
# Ludzie = bezimienne figurki makiety (bez twarzy), nie realne osoby.
# Użycie: ./generate-company.sh [nazwa ...]   (bez argumentów: wszystkie)
set -uo pipefail
cd "$(dirname "$0")"
cp -n ../../../assets/higgsfield-grafiki/izometria-biurko-po-orange.png style.png 2>/dev/null || true

COMMON='Użyj wbudowanego narzędzia image_gen (nie CLI fallback). Obraz PIONOWY 1024x1536. style.png w bieżącym katalogu = wzór stylu (NIE treści). KOLORYSTYKA MARKI FLOWBIZ, ściśle: prawie czarne tło #0B0B0D, ciemne grafitowe bryły #1D1D22, jedyny ciepły akcent pomarańczowy #FF6A1A (światło, poświata, krawędzie), problemy i awarie wyłącznie przygaszoną czerwienią #B8443C; żadnych innych mocnych kolorów (zero niebieskiego, zielonego, fioletu). Styl: czyste renderowanie 3D, miniaturowa makieta architektoniczna (diorama tilt-shift) w izometrii, matowe materiały, kinowe światło, płytka głębia ostrości, premium. Ludzie to małe, stylizowane figurki makiety bez rysów twarzy, w ciemnych ubraniach. BEZWZGLĘDNIE: zero tekstu, zero liter, zero cyfr, zero logotypów i szyldów w obrazie; ekrany monitorów pokazują tylko abstrakcyjne siatki i paski bez czytelnych znaków. Górna 1/4 kadru ciemna i spokojna (tam pójdzie tekst). Scena:'

prompt() {
  case "$1" in
    d1-company-chaos) echo 'cała firma produkcyjna jako przecięta makieta 3D widziana z góry pod kątem: na jednym poziomie biuro handlowe z biurkami, obok magazyn z regałami i kartonami, szwalnia z rzędem maszyn do szycia, rampa z małą ciężarówką. Wszędzie CHAOS: figurki ludzi biegną między działami z naręczami papierów i segregatorów, sterty wydruków na biurkach i podłodze, kartki fruwają w powietrzu, ktoś krzyczy do telefonu, kolejka przy drukarce, kartony porozrzucane w złych miejscach, między komputerami w działach splątane czerwone kable, nad kilkoma stanowiskami migają przygaszone czerwone lampki ostrzegawcze. Ciepła pomarańczowa poświata lamp biurowych w ciemności.' ;;
    d2-people-chaos) echo 'zbliżenie na makietę biura handlowego: kilka figurek ludzi przy biurkach zawalonych stertami wydruków i segregatorów, pomarańczowe karteczki samoprzylepne oblepiają monitory, monitory pokazują abstrakcyjne zielono-szare siatki arkuszy bez znaków, dwie figurki kłócą się nad dwoma różnymi wydrukami, trzecia trzyma słuchawkę telefonu i rozkłada ręce, czwarta niesie wieżę segregatorów, która się przechyla; kartki spadają z biurek; nad biurkami czerwone lampki ostrzegawcze; mocne światło lampy biurkowej w pomarańczu, reszta w ciemności.' ;;
    d3-company-order) echo 'ta sama firma produkcyjna jako przecięta makieta 3D (biuro handlowe, magazyn z regałami, szwalnia z maszynami, rampa z ciężarówką), ale teraz w PORZĄDKU: cała firma stoi na jednej szerokiej, grubej płycie-fundamencie świecącej od środka pomarańczem #FF6A1A; od fundamentu do każdego działu biegną cienkie świecące pomarańczowe linie łączące działy w jedną sieć; figurki ludzi spokojnie pracują przy czystych biurkach, kartony równo na regałach, ciężarówka ładowana; zero papierów na podłodze, zero czerwieni.' ;;
    e1-module-blocks) echo 'równa, stabilna wieża z pięciu identycznej szerokości ciemnych grafitowych bloków-modułów stojąca na szerszej, świecącej pomarańczowej płycie-fundamencie; KAŻDY blok ma na przedniej ścianie jedną dużą, prostą, wypukłą ikonę świecącą pomarańczem: od dołu (1) sylwetka dwóch osób, (2) kartka dokumentu z zagiętym rogiem, (3) karton paczki, (4) kula ziemska, (5) czteroramienna iskra; między blokami cienka pomarańczowa szczelina światła; brak liter i cyfr. Ciemne tło, pomarańczowa poświata pod fundamentem.' ;;
  esac
}
ALL="d1-company-chaos d2-people-chaos d3-company-order e1-module-blocks"

for n in ${@:-$ALL}; do
  [ -f "$n.png" ] && { echo "skip $n"; continue; }
  ( codex exec --skip-git-repo-check -s workspace-write -C "$PWD" \
      "$COMMON $(prompt "$n") Zapisz wynik w bieżącym katalogu jako $n.png" < /dev/null > "$n.log" 2>&1
    echo "done $n: $( [ -f "$n.png" ] && echo OK || echo BRAK )" ) &
done
wait
