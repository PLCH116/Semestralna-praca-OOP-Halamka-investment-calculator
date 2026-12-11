# Analýza financovania investície (NPC kalkulátor)
Semestrálna práca z OOP: porovnanie variantov financovania obstarania vozidla či stroja (Nákup za hotové, Bankový / VWFS úver, Operatívny leasing) pomocou metódy Čistých diskontovaných nákladov (NPC).

Program bol vytvorený pre Python 3.14 v prostredí IDLE. Podstata programu spočíva v interaktívnom zadaní vstupných parametrov investície a ich následnom vyhodnotení naprieč tromi odlišnými formami financovania. Výpočtové jadro je postavené na princípoch objektovo orientovaného programovania (dedičnosť, polymorfizmus, zapuzdrenie...), kde každá dcérska trieda implementuje vlastnú logiku peňažných tokov (*cash flow*), výpočtu splácania a daňových úspor.

Ďalším krokom programu je výpočet daňového štítu a dopadu investície na likviditu podniku. Daňové odpisy vychádzajú z českej legislatívy pre 2. odpisovú skupinu (11 % v prvom roku, 22,25 % v ďalších rokoch, vrátane jednorazového uplatnenia zostatkovej ceny pri skrátenej dobe držania). Na vyhodnotenie dopadu na finančné zdravie firmy program pracuje s reálnymi súvahovými údajmi spoločnosti **KLIMAKOM, s.r.o.** (k 31. 12. 2024).

Pred spustením samotnej používateľskej časti program automaticky vykoná sadu jednotkových testov (`assert`), ktoré overujú matematickú konzistentnosť výpočtov, funkčnosť magických metód aj správne vyhadzovanie výnimiek pri chybných vstupoch.

Po zadaní všetkých parametrov prebehne výpočet a program zoradí varianty podľa výhodnosti (najnižšieho NPC), vypíše prehľadné textové zhrnutie do konzoly a vykreslí manažérsky dashboard so 4 grafmi:
1. **Celkový diskontovaný náklad (NPC)** – porovnanie celkovej nákladovosti jednotlivých variantov v súčasnej hodnote.
2. **Kumulatívny odtok peňazí (Rok 0 až n)** – vývoj reálnych hotovostných výdavkov v čase.
3. **Pohotová likvidita podniku v Roku 0 (%)** – dopad počiatočného výdavku (celá cena, akontácia 20 %, nulová akontácia) na likviditu podniku.
4. **Ročná daňová úspora podniku (Rok 1 až n)** – porovnanie daňového štítu z odpisov, úrokov a leasingových splátok.

### Schéma programu

```text
FinancingOption (Rodičovská trieda: validácia, odpisy, výpočet NPC, __eq__, __repr__)
 ├── CashOption (Nákup za hotové)
 ├── LoanOption (Bankový / VWFS úver – anuitné splátky + úrokový daňový štít)
 └── OperativeLeasingOption (Operatívny leasing – mesačné nájomné + 100 % daňová uznateľnosť)
        ▲
        │ (združuje a vyhodnocuje)
InvestmentEvaluator (Manažérska trieda: rozvahové dáta podniku, textový výpis, 2x2 dashboard)
Overovanie vstupov a testy funkčnosti
```

## Inštalácia knižníc
Program pracuje s 2 externými knižnicami pre numerické výpočty a vizualizáciu dát, ktoré je potrebné mať nainštalované pred spustením programu. Knižnice sa inštalujú zadaním nasledujúcich príkazov do Terminálu:

1) Knižnica na vykreslenie manažérskeho dashboardu a grafov:
```bash
pip install matplotlib
```

2) Knižnica na vektorové výpočty a rozloženie stĺpcov v grafoch:
```bash
pip install numpy
```

## Spustenie programu
V priečinku projektu je uložený hlavný spustiteľný súbor `main.py` a dokumentácia `README.md`. Na spustenie je potrebné otvoriť terminál priamo v priečinku, v ktorom je súbor uložený. Cesta v termináli vyzerá napr. takto:
```bash
PS C:\Users\uzivatel\Desktop\OOP\investicna_kalkulacka>
```

Program sa spustí zadaním nasledujúceho príkazu do terminálu:
```bash
python main.py
```

Po spustení prebehnú automatické testy (`[OK] Všetky automatické testy (assert) prebehli úspešne.`) a program vyzve používateľa na zadanie 5 vstupných parametrov v konzole:
1. **Obstarávacia cena vozidla/stroja v CZK** – *povinný údaj* (povolené v rozmedzí `0` až `2 500 000 CZK`).
2. **Diskontná sadzba podniku** – voliteľný údaj (pri stlačení klávesu `Enter` sa použije východisková hodnota `8 %`).
3. **Úroková sadzba úveru/leasingu** – voliteľný údaj v rozmedzí `4 %` až `12 %` (východisková hodnota `6.5 %`).
4. **Dĺžka splácania v rokoch** – voliteľný údaj v rozmedzí `1` až `6` rokov (východisková hodnota `5` rokov).
5. **Zostatková trhová hodnota auta (%)** – voliteľný údaj (východisková hodnota `30 %`).

Program akceptuje rôzne formáty zápisu čísel (napr. `6.5`, `6,5%` aj `0.065`). Ak používateľ zadá neplatnú hodnotu (záporné číslo, text alebo sadzbu mimo povoleného intervalu), program nespadne, ale zachytí výnimku, vypíše zrozumiteľné upozornenie a vyzve na opakované zadanie danej položky.

Program dobehne v momente, keď sa v konzole vypíše textové vyhodnotenie a otvorí sa okno so 4 výslednými grafmi.