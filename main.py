import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------
# 1. Neplatné vstupy
# ---------------------------------------------------------

#Triedy pokrývajúce neplatné vstupy od užívateľa a správy, ktoré sa vypíšu.
class InvalidPriceError(Exception):
    def __init__(self):
        super().__init__("Obstarávacia cena je povinný údaj! Musí byť väčšia ako 0 CZK a maximálne 2 500 000 CZK.")


class InvalidInterestRateError(Exception):
    def __init__(self):
        super().__init__("Úroková sadzba musí byť v rozmedzí od 4 % do 12 % (napr. 6.5 alebo 0.065).")


class InvalidRateError(Exception):
    def __init__(self):
        super().__init__("Sadzba (diskontná / zostatková) nesmie byť záporné číslo.")


class InvalidYearsError(Exception):
    def __init__(self):
        super().__init__("Dĺžka splácania musí byť v rozmedzí 1 až 6 rokov (pre 2. odpisovú skupinu).")


# ---------------------------------------------------------
# 2. Rodičovská trieda pre možnosti financovania
# ---------------------------------------------------------
class FinancingOption:
    """Rodičovská výpočetná trieda slúžiaca na výpočet NPC s kontrolou platnosti vstupov"""
    def __init__(self, name: str, asset_price: float, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5, residual_val_pct: float = 0.30):
        if asset_price <= 0 or asset_price > 2500000:
            raise InvalidPriceError()
        if discount_rate < 0 or residual_val_pct < 0:
            raise InvalidRateError()
        if not (1 <= years <= 6):
            raise InvalidYearsError()

        #Priradenie hodnôt od užívateľa do atribútov
        self.name = name
        self.asset_price = asset_price
        self.tax_rate = tax_rate
        self.discount_rate = discount_rate
        self.years = years
        self.residual_val_pct = residual_val_pct
        self.residual_value = asset_price * residual_val_pct

    def get_depreciation(self):
        """Vráti ročné daňové odpisy pre 2. odpisovú skupinu v ČR (1. rok 11 %, 2.–5. rok 22,25 %)."""
        base_rates = [0.11, 0.2225, 0.2225, 0.2225, 0.2225] 

        if self.years >= 5:
            rates = base_rates + [0.0] * (self.years - 5)  #Po 5. roku je majetok už 100 % odpísaný (v 6. roku 0 %)
        else:
            rates = base_rates[:self.years]  #Ročné sadzby pre daný počet rokov
            unamortized = 1.0 - sum(rates)  #Neodepísaná daňová zostatková cena
            rates[-1] += unamortized  #Zostatkovej ceny do daňových nákladov v poslednom roku

        depreciation = [self.asset_price * r for r in rates]  #Výpočet odpisov pre jednotlivé roky
        assert abs(sum(depreciation) - self.asset_price) < 1e-5, "Overenie odpisov: súčet odpisov sa nerovná cene majetku."
        return depreciation

    def calculate_cash_flows(self):
        """Vypíše error v prípade zabudnutia implementácie výpočtu CF v dcérskych triedach"""
        raise NotImplementedError("Dcérska trieda musí implementovať výpočet cash flow.")  #NotImplementedError automaticky zabudovaný v Pythone

    def calculate_npc(self):
        """Vypočíta Čistý diskontovaný náklad (Net Present Cost - NPC)."""
        outflows, tax_shields, terminal_values = self.calculate_cash_flows()  #Vyvolanie funkcie z dcérskych tried
        expected_len = self.years + 1
        assert len(outflows) == len(tax_shields) == len(terminal_values) == expected_len, "Overenie konzistentnosti dĺžky zoznamov."

        npc = 0.0
        net_cash_flows = []

        for t in range(self.years + 1):  #Výpočet CF pre jednotlivé roky a diskontovanie na súčasnú hodnotu
            net_cf = outflows[t] - tax_shields[t] - terminal_values[t]
            net_cash_flows.append(net_cf)
            npc += net_cf / ((1 + self.discount_rate) ** t)

        return npc, net_cash_flows, outflows, tax_shields, terminal_values

    def __eq__(self, other):  #Obsahové porovnanie nezávislých objektov podľa atribútov (nie len miesta v pamäti)
        return self.name == other.name and self.asset_price == other.asset_price

    def __repr__(self):  #Sprehľadnenie printovaných zápisov, dedí ho každá dcérska trieda
        return f"Možnosť({self.name}, Cena: {self.asset_price:,.0f} CZK)"


# ---------------------------------------------------------
# 3. DCÉRSKE TRIEDY
# ---------------------------------------------------------
class CashOption(FinancingOption):
    def __init__(self, asset_price: float, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5, residual_val_pct: float = 0.30):  #Prepísanie parametrov rodiča
        super().__init__("Nákup za hotové", asset_price, tax_rate, discount_rate, years, residual_val_pct)  #Odoslanie parametrov rodičovi

    def calculate_cash_flows(self):  #Prekrytie rodičovskej metódy na výpočet CF
        outflows = [0.0] * (self.years + 1) 
        tax_shields = [0.0] * (self.years + 1)
        terminal_values = [0.0] * (self.years + 1)  #Vytvorí list s 0.0 poľami pre počet rokov

        outflows[0] = self.asset_price  #Zápis do roku 0
        depreciation = self.get_depreciation()
        for t in range(1, self.years + 1):
            tax_shields[t] = depreciation[t - 1] * self.tax_rate  #Daňový štít len z odpisov

        terminal_values[self.years] = self.residual_value  #Zápis zostatkovej hodnoty do posledného prvku zoznamu
        return outflows, tax_shields, terminal_values  #Odoslanie vypočítaných atribútov k vyvolaniu


class LoanOption(FinancingOption):
    def __init__(self, asset_price: float, down_payment_pct: float = 0.20, interest_rate: float = 0.065, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5, residual_val_pct: float = 0.30):
        if not (0.04 <= interest_rate <= 0.12):
            raise InvalidInterestRateError()
        super().__init__("Bankový / VWFS úver", asset_price, tax_rate, discount_rate, years, residual_val_pct)

        self.down_payment_pct = down_payment_pct  #Priradenie špecifických hodnôt pre úver
        self.interest_rate = interest_rate

    def calculate_cash_flows(self):
        """Prekrytie metódy pre výpočet anuitných splátok a daňového štítu z úrokov a odpisov."""
        outflows = [0.0] * (self.years + 1)
        tax_shields = [0.0] * (self.years + 1)
        terminal_values = [0.0] * (self.years + 1)

        down_payment = self.asset_price * self.down_payment_pct  #Výpočet akontácie
        loan_amount = self.asset_price - down_payment
        outflows[0] = down_payment

        r = self.interest_rate
        n = self.years
        annual_pmt = loan_amount * (r * (1 + r) ** n) / ((1 + r) ** n - 1)  #Výpočet ročnej anuitnej splátky

        balance = loan_amount
        depreciation = self.get_depreciation()

        for t in range(1, self.years + 1):
            interest = balance * r  #Úrok zo zvyšku úveru
            principal = annual_pmt - interest  #Znižovanie dlhu
            balance -= principal

            outflows[t] = annual_pmt
            tax_shields[t] = (depreciation[t - 1] + interest) * self.tax_rate  #Úspora na daniach = Odpisy + úroky 

        assert abs(balance) < 1e-4, "Úver musí byť po poslednej splátke úplne splatený."
        terminal_values[self.years] = self.residual_value
        return outflows, tax_shields, terminal_values


class OperativeLeasingOption(FinancingOption):
    def __init__(self, asset_price: float, interest_rate: float = 0.065, service_pct: float = 0.015, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5, residual_val_pct: float = 0.30):
        if not (0.04 <= interest_rate <= 0.12):
            raise InvalidInterestRateError()
        super().__init__("Operatívny leasing", asset_price, tax_rate, discount_rate, years, residual_val_pct)

        self.interest_rate = interest_rate  #Špeciálne atribúty pre leasing
        self.service_pct = service_pct

    def calculate_monthly_rent(self):
        """Dynamicky vypočíta mesačné nájomné z obstarávacej ceny auta."""
        depreciated_val = self.asset_price - self.residual_value  #Strata na hodnote (toto sa spláca)
        r = self.interest_rate
        n = self.years

        annuity_deprec = depreciated_val * (r * (1 + r) ** n) / ((1 + r) ** n - 1)  #Splátka straty hodnoty
        interest_residual = self.residual_value * r  #Úrok z aktuálnej zostatkovej hodnoty
        service_cost = self.asset_price * self.service_pct

        annual_rent = annuity_deprec + interest_residual + service_cost   #Ročná splátka
        return annual_rent / 12  #Využíva sa v print_summary

    def calculate_cash_flows(self):
        outflows = [0.0] * (self.years + 1)
        tax_shields = [0.0] * (self.years + 1)
        terminal_values = [0.0] * (self.years + 1)

        outflows[0] = 0.0  #V roku 0 nie je žiaden výdaj peňazí pri leasingu
        monthly_rent = self.calculate_monthly_rent()
        annual_rent = monthly_rent * 12  #CF potrebujeme počítať pre roky

        for t in range(1, self.years + 1):
            outflows[t] = annual_rent
            tax_shields[t] = annual_rent * self.tax_rate

        terminal_values[self.years] = 0.0  #Zostatková hodnota je 0 lebo žiadne auto nemáme
        return outflows, tax_shields, terminal_values


# ---------------------------------------------------------
# 4. Vyhodnotenie modelu
# ---------------------------------------------------------

#Hlavná trieda združujúca všetky varianty financovania, výpis výsledkov a grafy
class InvestmentEvaluator:
    def __init__(self, asset_price: float, discount_rate: float = 0.08, interest_rate: float = 0.065, years: int = 5, residual_val_pct: float = 0.30):

        #Už to nie je dcérska trieda, čiže všetko treba priradiť znova
        self.asset_price = asset_price
        self.discount_rate = discount_rate
        self.interest_rate = interest_rate
        self.years = years
        self.residual_val_pct = residual_val_pct
        self.tax_rate = 0.21

        # Dáta z rozvahy KLIMAKOM, s.r.o. k 31.12.2024 (v CZK)
        self.company_cash = 23550000.0
        self.company_short_liab = 24675000.0
        self.company_total_debt = 26264000.0
        self.company_assets = 113204000.0

        #Vytvorenie zoznamu inštancií všetkých troch variantov financovania
        self.options = [
            CashOption(asset_price, discount_rate=discount_rate, years=years, residual_val_pct=residual_val_pct),
            LoanOption(asset_price, interest_rate=interest_rate, discount_rate=discount_rate, years=years, residual_val_pct=residual_val_pct),
            OperativeLeasingOption(asset_price, interest_rate=interest_rate, discount_rate=discount_rate, years=years, residual_val_pct=residual_val_pct)
        ]  #Zápis years=years obchádza nutnosť dbať na pozíciu v zozname. Ak hore inak tak napr. years=doba_splacania

    def print_summary(self):
        """Vypíše textové zhrnutie nákladov, daňových úspor a určí najvýhodnejší variant."""
        print(f"\n========================================================")
        print(f"  POROVNANIE FINANCOVANIA PRE INVESTÍCIU: {self.asset_price:,.0f} CZK")
        print(f"========================================================")

        results = []
        for opt in self.options:  #zoznam options vyššie
            npc, net_cf, outflows, shields, term = opt.calculate_npc()  #return z calculate_npc, nezaleží na názvoch môžme premenovať (záleží na pozícii)
            results.append((opt.name, npc))
            total_paid = sum(outflows)

            if isinstance(opt, OperativeLeasingOption):  #isinstance overí či aktuálna opt je práve leasing a vypíše špecificky pre neho
                m_rent = opt.calculate_monthly_rent()
                print(f" Varianta: {opt.name:<22} | NPC: {npc:,.2f} CZK | Splátka: {m_rent:,.0f} CZK/mes.")
                print(f"   ├─ Celkovo zaplatené ({self.years} rokov): {total_paid:,.2f} CZK")
                print(f"   └─ Daňová úspora (Rok 1–{self.years}): {shields[1]:,.2f} CZK/rok\n")
            elif isinstance(opt, CashOption) and self.years == 5:  #Zjednodušený výpis pre štandardné 5-ročné odpisovanie
                print(f" Varianta: {opt.name:<22} | NPC: {npc:,.2f} CZK")
                print(f"   ├─ Celkovo zaplatené ({self.years} rokov): {total_paid:,.2f} CZK")
                print(f"   └─ Daňová úspora: Rok 1: {shields[1]:,.2f} CZK | Rok 2–5: {shields[2]:,.2f} CZK/rok\n")
            else:  #Výpis po jednotlivých rokoch pre úver alebo odlišný horizont odpisovania
                print(f" Varianta: {opt.name:<22} | NPC: {npc:,.2f} CZK")
                print(f"   ├─ Celkovo zaplatené ({self.years} rokov): {total_paid:,.2f} CZK")
                shield_str = " | ".join([f"Rok {t}: {shields[t]:,.2f} CZK" for t in range(1, self.years + 1)])  #Spojí daňové úspory jednotlivých rokov
                note = " (vrátane odpisu zostatkovej ceny)" if self.years < 5 else ""  #Pripíše sa ak odpisujeme kratšie ako 5 rokov
                print(f"   └─ Daňová úspora: {shield_str}{note}\n")

        results.sort(key=lambda x: x[1])  #Ak by sme zavolali prázdne zoradilo by podľa abecedy, x: popisuje dvojicu x[1] určuje, že sa triedi podľa indexu 1, lambda je anonymná funkcia (vyhneme sa def)
        print(f"--------------------------------------------------------")
        print(f" >>> NAJVÝHODNEJŠIA MOŽNOSŤ (Podľa NPC): {results[0][0]} (NPC: {results[0][1]:,.2f} CZK)")
        print(f"--------------------------------------------------------")
        print(f" SUMMARY VSTUPNÝCH VÝPOČTOVÝCH ÚDAJOV:")
        print(f"  • Obstarávacia cena vozidla:      {self.asset_price:,.0f} CZK")
        print(f"  • Diskontná sadzba podniku (r):    {self.discount_rate * 100:.2f} %")
        print(f"  • Úroková sadzba úveru/leasingu:   {self.interest_rate * 100:.2f} %")
        print(f"  • Dĺžka splácania / obdobia:       {self.years} rokov")
        print(f"  • Zostatková hodnota auta (%):     {self.residual_val_pct * 100:.1f} % ({self.asset_price * self.residual_val_pct:,.0f} CZK)")
        print(f"  • Sadzba dane z príjmov:           {self.tax_rate * 100:.2f} %")
        print(f"========================================================\n")

    def plot_dashboard(self):
        """Vytvorí manažérsky dashboard so 4 grafmi (2x2 grid)."""
        fig, axs = plt.subplots(2, 2, figsize=(14, 9))
        fig.suptitle(f"Manažérsky Dashboard: Analýza nákupu vozidla ({self.asset_price:,.0f} CZK)\nKontext: KLIMAKOM, s.r.o.",
                     fontsize=14, fontweight='bold')

        names = [opt.name for opt in self.options]
        colors = ['#e74c3c', '#3498db', '#2ecc71']

        # -----------------------------------------------------
        # GRAF 1: Čistý diskontovaný náklad (NPC)
        # -----------------------------------------------------
        npcs = [opt.calculate_npc()[0] for opt in self.options]
        bars1 = axs[0, 0].bar(names, npcs, color=colors)
        axs[0, 0].set_title("1. Celkový diskontovaný náklad (NPC)", fontweight='bold')
        axs[0, 0].set_ylabel("CZK")
        axs[0, 0].grid(axis='y', linestyle='--', alpha=0.6)  #Alpha určuje priehľadnosť prvku
        for bar in bars1:
            h = bar.get_height()
            axs[0, 0].text(bar.get_x() + bar.get_width()/2., h + 3000, f"{h:,.0f} Kč", ha='center', va='bottom', fontsize=9, fontweight='bold')
            #Výpočet polohy textu na základe jednotiek a polohy grafu.

        # -----------------------------------------------------
        # GRAF 2: Kumulatívny odtok peňazí (Cash Outflow v čase)
        # -----------------------------------------------------
        years_x = list(range(self.years + 1))
        for i, opt in enumerate(self.options):  #enumerate berie index (uloží do i) a objekt (uloží do opt)
            _, _, outflows, _, _ = opt.calculate_npc()  #calculate.npc vracia 5 hodnôt, pomocou _ vieme odhodiť nepotrebné
            cum_outflows = [sum(outflows[:t+1]) for t in range(len(outflows))]  #Vytvorenie zoznamu pomocou rezu a postupného sčítania prvkov outflows
            axs[0, 1].plot(years_x, cum_outflows, marker='o', label=opt.name, color=colors[i], linewidth=2)

        axs[0, 1].set_title(f"2. Kumulatívny odtok peňazí (Rok 0 až {self.years})", fontweight='bold')
        axs[0, 1].set_xlabel("Rok")
        axs[0, 1].set_ylabel("Kumulatívny výdavok (CZK)")
        axs[0, 1].legend()
        axs[0, 1].grid(True, linestyle='--', alpha=0.6)

        # -----------------------------------------------------
        # GRAF 3: Dopad na Pohotovú Likviditu (Cash Ratio)
        # -----------------------------------------------------
        initial_liquidity = (self.company_cash / self.company_short_liab) * 100
        liquidity_values = [initial_liquidity]

        cash_after_cash = self.company_cash - self.asset_price
        cash_after_loan = self.company_cash - (self.asset_price * 0.20)  #0.2 je 20% down_payment ale nemám to ako premennú
        cash_after_lease = self.company_cash

        liquidity_values.append((cash_after_cash / self.company_short_liab) * 100)
        liquidity_values.append((cash_after_loan / self.company_short_liab) * 100)
        liquidity_values.append((cash_after_lease / self.company_short_liab) * 100)

        labels_liq = ['Pôvodná', 'Hotovosť', 'Úver', 'Op. Leasing']
        colors_liq = ['#95a5a6', '#e74c3c', '#3498db', '#2ecc71']

        bars3 = axs[1, 0].bar(labels_liq, liquidity_values, color=colors_liq)
        axs[1, 0].set_title("3. Pohotová Likvidita podniku v Roku 0 (%)", fontweight='bold')
        axs[1, 0].set_ylabel("Likvidita (%)")
        axs[1, 0].grid(axis='y', linestyle='--', alpha=0.6)
        for bar in bars3:
            h = bar.get_height()
            axs[1, 0].text(bar.get_x() + bar.get_width()/2., h + 0.5, f"{h:.2f} %", ha='center', va='bottom', fontsize=9, fontweight='bold')

        # -----------------------------------------------------
        # GRAF 4: Ročné daňové úspory (Daňový štít v rokoch 1 až n)
        # -----------------------------------------------------
        years_1_n = list(range(1, self.years + 1))
        x = np.arange(len(years_1_n))  #Pole z knižnice numpy, povoľuje pripočítať desatinné čísla
        width = 0.25

        for i, opt in enumerate(self.options):
            _, _, _, shields, _ = opt.calculate_npc()
            shields_1_n = shields[1:]  #Vynechanie 0tého prvku
            axs[1, 1].bar(x + (i * width), shields_1_n, width, label=opt.name, color=colors[i])  #Vytvára skupinový stĺpcový graf so šírkou 0,25

        axs[1, 1].set_title(f"4. Ročná daňová úspora podniku (Rok 1 až {self.years})", fontweight='bold')
        axs[1, 1].set_xlabel("Rok")
        axs[1, 1].set_ylabel("Daňová úspora (CZK)")
        axs[1, 1].set_xticks(x + width)  #Umiestnenie do stredu
        axs[1, 1].set_xticklabels([f"Rok {t}" for t in years_1_n])
        axs[1, 1].legend(fontsize=9)
        axs[1, 1].grid(axis='y', linestyle='--', alpha=0.6)

        plt.tight_layout()  #Automatické zarovnanie grafov
        plt.show()


# ---------------------------------------------------------
# POMOCNÉ FUNKCIE PRE VALIDÁCIU VSTUPOV
# ---------------------------------------------------------

#Prevod a overenie povinnej obstarávacej ceny z textového vstupu na číslo
def parse_mandatory_price(prompt_text: str) -> float:
    val_str = input(prompt_text).strip().replace(",", ".")  #Odstraňuje medzeru a nahrádza čiarku bodkou
    if not val_str:
        raise InvalidPriceError()
    val = float(val_str)
    if val <= 0 or val > 2500000:
        raise InvalidPriceError()
    return val


#Prevod percentuálnych vstupov na desatinné číslo alebo dosadenie predvolenej hodnoty
def parse_percent_input(prompt_text: str, default_val: float, is_interest: bool = False) -> float:  #Bool určuje že očakávaná hodnota je False a teda kontroluje iba či nie je záporná
    val_str = input(prompt_text).strip().replace("%", "").replace(",", ".")
    if not val_str:
        val = default_val  #Ak užívateľ stlačí Enter použije sa prednastavená hodnota
    else:
        val = float(val_str)
        if val > 1.0:  #Prevod percent z napr. 6.5 na 0.065
            val /= 100.0

    if is_interest:
        if not (0.04 <= val <= 0.12):
            raise InvalidInterestRateError()
    else:
        if val < 0:
            raise InvalidRateError()

    return val


#Prevod a kontrola celého čísla pre dĺžku splácania (1 až 6 rokov)
def parse_int_input(prompt_text: str, default_val: int) -> int:
    val_str = input(prompt_text).strip()
    if not val_str:
        val = default_val
    else:
        val = int(val_str)

    if not (1 <= val <= 6):
        raise InvalidYearsError()
    return val


#Opakuje požiadavku na zadanie vstupu, kým používateľ nezadá platnú hodnotu.
def prompt_until_valid(parse_func, prompt_text: str, *args, **kwargs):
    while True:
        try:
            return parse_func(prompt_text, *args, **kwargs)  #*(args) zbiera bezmenné hodnoty oddelené čiarkou, **(kwargs) zbiera údaje zapísané názov=hodnota (is_interest=True)
        except (InvalidPriceError, InvalidInterestRateError, InvalidRateError, InvalidYearsError) as e:
            print(f"  [!] Chyba vstupu: {e} Skúste to prosím znova.\n")
        except ValueError:
            print("  [!] Chyba: Zadaná hodnota musí byť platné číslo! Skúste to prosím znova.\n")  #Ak užívateľ zadá niečo na čo program nie je pripravený vypíše toto


# ---------------------------------------------------------
# 5. AUTOMATICKÉ TESTY FUNKČNOSTI
# ---------------------------------------------------------
def run_tests():
    """Overí matematickú presnosť, OOP mechanizmy a validáciu vstupov."""
    # 1. Test matematického invariantu pri 0 % diskonte (NPC = čistý nediskontovaný tok)
    cash_zero_disc = CashOption(1000000, discount_rate=0.0, years=5, residual_val_pct=0.30)
    npc_zero, _, outflows, shields, term = cash_zero_disc.calculate_npc()
    expected_zero_npc = sum(outflows) - sum(shields) - sum(term)
    assert abs(npc_zero - expected_zero_npc) < 1e-5, "Pri 0 % diskonte sa NPC musí rovnať súčtu čistých tokov."

    #1b. Test odpisov pri skrátenom držaní (3 roky) a predĺženom splácaní (6 rokov)
    dep_3y = CashOption(1000000, years=3).get_depreciation()
    assert abs(dep_3y[0] - 110000.0) < 1e-5, "V 1. roku musí byť odpis 11 % aj pri 3-ročnom horizonte."
    assert abs(dep_3y[1] - 222500.0) < 1e-5, "V 2. roku musí byť odpis 22,25 %."

    dep_6y = CashOption(1000000, years=6).get_depreciation()
    assert abs(dep_6y[5] - 0.0) < 1e-5, "V 6. roku musí byť odpis 0 CZK, keďže majetok je už odpísaný."

    # 2. Test referenčného príkladu z dokumentácie (2 099 000 CZK, bazálne parametre)
    ev = InvestmentEvaluator(2099000, discount_rate=0.08, interest_rate=0.065, years=5, residual_val_pct=0.30)
    npcs = {opt.name: opt.calculate_npc()[0] for opt in ev.options}
    assert abs(npcs["Nákup za hotové"] - 1324764.25) < 0.1, "Nesprávne NPC pre Nákup za hotové."
    assert abs(npcs["Bankový / VWFS úver"] - 1198987.66) < 0.1, "Nesprávne NPC pre Bankový úver."
    assert abs(npcs["Operatívny leasing"] - 1343643.00) < 0.1, "Nesprávne NPC pre Operatívny leasing."
    assert npcs["Bankový / VWFS úver"] < npcs["Nákup za hotové"], "Úver musí byť v bazálnom scenári výhodnejší ako hotovosť."

    # 3. Test OOP dedičnosti a magickej metódy __eq__
    assert CashOption(850000) == CashOption(850000), "Dva identické varianty sa musia rovnať."
    assert CashOption(850000) != LoanOption(850000), "Odlišné formy financovania sa nesmú rovnať."
    for opt in ev.options:
        assert isinstance(opt, FinancingOption), "Každý variant musí dediť z bázovej triedy FinancingOption."
        #Isinstance dokáže overiť aj dedičnosť, či každá opt dedí z FinancingOption

    # 4. Negatívne testy – overenie vyhadzovania vlastných výnimiek pri chybných vstupoch
    try:
        CashOption(-50000)
        assert False, "Záporná cena mala vyhodiť InvalidPriceError!"  #Ak chybu nevypíše test zlyhal
    except InvalidPriceError:
        pass  #Ak vyhodí chybu test prešiel

    try:
        LoanOption(850000, interest_rate=0.15)
        assert False, "Úrok 15 % mal vyhodiť InvalidInterestRateError!"
    except InvalidInterestRateError:
        pass

    try:
        OperativeLeasingOption(850000, years=7)
        assert False, "Doba splácania 7 rokov mala vyhodiť InvalidYearsError!"
    except InvalidYearsError:
        pass

    try:
        CashOption(850000, discount_rate=-0.02)
        assert False, "Záporný diskont mal vyhodiť InvalidRateError!"
    except InvalidRateError:
        pass

    print("[OK] Všetky automatické testy (asserty) prebehli úspešne.\n")


# ---------------------------------------------------------
# 6. SPÚŠŤACÍ KÓD (Interaktívna časť)
# ---------------------------------------------------------
if __name__ == "__main__":  #Magická funkcia pythonu, interaktívna časť sa spustí len ak sú v tomto súbore aj triedy
    run_tests()

    print("--- INŽINIERSKA EKONÓMIA KALKULÁTOR ---")
    print("Obstarávacia cena je povinná. Pri ostatných položkách stlačte Enter pre použitie prednastavenej hodnoty.\n")

    try:  #Využitím prompt_until_valid sa opakuje požiadavka na input aj napriek chybným inputom
        # 1. Obstarávacia cena (POVINNÁ)
        price = prompt_until_valid(parse_mandatory_price, "1. Zadajte obstarávaciu cenu vozidla/stroja v CZK (POVINNÉ, napr. 850000): ")

        # 2. Diskontná sadzba (VOLITEĽNÁ)
        discount_rate = prompt_until_valid(parse_percent_input, "2. Diskontná sadzba podniku [východisková: 8%]: ", 0.08)

        # 3. Úroková sadzba (VOLITEĽNÁ - reštrikcia 4% až 12%)
        interest_rate = prompt_until_valid(parse_percent_input, "3. Úroková sadzba úveru/leasingu (4% - 12%) [východisková: 6.5%]: ", 0.065, is_interest=True)

        # 4. Dĺžka splácania (VOLITEĽNÁ - reštrikcia max. 6 rokov)
        years = prompt_until_valid(parse_int_input, "4. Dĺžka splácania v rokoch (1 - 6 rokov) [východisková: 5]: ", 5)

        # 5. Zostatková hodnota (VOLITEĽNÁ)
        residual_pct = prompt_until_valid(parse_percent_input, "5. Zostatková trhová hodnota auta (%) [východisková: 30%]: ", 0.30)

        # Priradenie triedy vyhodnotenia s parametrami od užívateľa
        evaluator = InvestmentEvaluator(
            asset_price=price,
            discount_rate=discount_rate,
            interest_rate=interest_rate,
            years=years,
            residual_val_pct=residual_pct
        )

        evaluator.print_summary()
        evaluator.plot_dashboard()

    except KeyboardInterrupt:  #Ukončenie programu užívateľom (Ctrl+C)
        print("\nProgram bol ukončený používateľom.")
