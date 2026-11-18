# Evaluátor variantov financovania firemných investícií (OOP + Inžinierska ekonómia)

Objektovo orientovaná aplikácia v jazyku Python na ekonomické porovnanie variantov financovania firemnej investície (**Nákup za hotové**, **Bankový / VWFS úver**, **Operatívny leasing**) na základe Čistých diskontovaných nákladov (**NPC**), daňových štítov a dopadu na pohotovú likviditu podniku (modelované na dátach spoločnosti KLIMAKOM, s.r.o.).

## Použité OOP princípy
* **Dedičnosť a Polymorfizmus:** Bázová trieda `FinancingOption` zapuzdruje diskontovanie a výpočet NPC; dcérske triedy (`CashOption`, `LoanOption`, `OperativeLeasingOption`) prekrývajú metódu `calculate_cash_flows()`.
* **Zapuzdrenie a správa stavu:** Trieda `InvestmentEvaluator` uchováva účtovné dáta podniku, spravuje kolekciu finančných variantov a generuje manažérsky dashboard.
* **Ošetrenie chýb:** Vlastné výnimky (`InvalidPriceError`, `InvalidInterestRateError`, `InvalidRateError`, `InvalidYearsError`) validujú vstupy používateľa.

## Inštalácia a spustenie
```bash
pip install -r requirements.txt
python main.py