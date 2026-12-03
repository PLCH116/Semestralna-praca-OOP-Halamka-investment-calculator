import matplotlib.pyplot as plt


# ---------------------------------------------------------
# 1. Neplatné vstupy
# ---------------------------------------------------------
class InvalidPriceError(Exception):
    def __init__(self):
        super().__init__("Cena investície musí byť väčšia ako 0 CZK a maximálne 2 500 000 CZK.")


# ---------------------------------------------------------
# 2. Rodičovská trieda pre možnosti financovania
# ---------------------------------------------------------
class FinancingOption:
    def __init__(self, name: str, asset_price: float, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5):
        if asset_price <= 0 or asset_price > 2500000:
            raise InvalidPriceError()

        self.name = name
        self.asset_price = asset_price
        self.tax_rate = tax_rate
        self.discount_rate = discount_rate
        self.years = years

    def get_depreciation(self):
        """Vráti ročné daňové odpisy pre 2. odpisovú skupinu v ČR (11% 1. rok, 22.25% 2.-5. rok)."""
        rates = [0.11, 0.2225, 0.2225, 0.2225, 0.2225]
        return [self.asset_price * r for r in rates]

    def calculate_cash_flows(self):
        """Vypíše error v prípade zabudnutia implementácie výpočtu CF v dcérskych triedach"""
        raise NotImplementedError("Dcérska trieda musí implementovať výpočet cash flow.")

    def calculate_npc(self):
        """Vypočíta Čistý diskontovaný náklad (Net Present Cost - NPC)."""
        outflows, tax_shields = self.calculate_cash_flows()
        npc = 0.0
        net_cash_flows = []

        for t in range(self.years + 1):
            net_cf = outflows[t] - tax_shields[t]
            net_cash_flows.append(net_cf)
            # Diskontovanie: Net CF / (1 + r)^t
            npc += net_cf / ((1 + self.discount_rate) ** t)

        return npc, net_cash_flows, outflows, tax_shields

    def __eq__(self, other):
        return self.name == other.name and self.asset_price == other.asset_price

    def __repr__(self):
        return f"Možnosť({self.name}, Cena: {self.asset_price:,.0f} CZK)"


# ---------------------------------------------------------
# 3. DCÉRSKE TRIEDY 
# ---------------------------------------------------------
class CashOption(FinancingOption):
    def __init__(self, asset_price: float, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5):
        super().__init__("Nákup za hotové", asset_price, tax_rate, discount_rate, years)

    def calculate_cash_flows(self):
        outflows = [0.0] * (self.years + 1)
        tax_shields = [0.0] * (self.years + 1)

        # Rok 0: Výdavok celej sumy za auto
        outflows[0] = self.asset_price

        # Roky 1-5: Daňový štít z odpisov majetku
        depreciation = self.get_depreciation()
        for t in range(1, self.years + 1):
            tax_shields[t] = depreciation[t - 1] * self.tax_rate

        return outflows, tax_shields


class LoanOption(FinancingOption):
    def __init__(self, asset_price: float, down_payment_pct: float = 0.20, interest_rate: float = 0.065, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5):
        super().__init__("Bankový úver", asset_price, tax_rate, discount_rate, years)
        self.down_payment_pct = down_payment_pct
        self.interest_rate = interest_rate

    def calculate_cash_flows(self):
        outflows = [0.0] * (self.years + 1)
        tax_shields = [0.0] * (self.years + 1)

        down_payment = self.asset_price * self.down_payment_pct
        loan_amount = self.asset_price - down_payment

        # Rok 0: Akontácia
        outflows[0] = down_payment

        # Anuitná ročná splátka úveru
        r = self.interest_rate
        n = self.years
        annual_pmt = loan_amount * (r * (1 + r) ** n) / ((1 + r) ** n - 1)

        balance = loan_amount
        depreciation = self.get_depreciation()

        for t in range(1, self.years + 1):
            interest = balance * r
            principal = annual_pmt - interest
            balance -= principal

            outflows[t] = annual_pmt
            # Daňový štít = (odpis majetku + zaplatený úrok) * sadzba dane
            tax_shields[t] = (depreciation[t - 1] + interest) * self.tax_rate

        return outflows, tax_shields


class LeasingOption(FinancingOption):
    def __init__(self, asset_price: float, down_payment_pct: float = 0.20, lease_coef: float = 1.12, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5):
        super().__init__("Finančný leasing", asset_price, tax_rate, discount_rate, years)
        self.down_payment_pct = down_payment_pct
        self.lease_coef = lease_coef

    def calculate_cash_flows(self):
        outflows = [0.0] * (self.years + 1)
        tax_shields = [0.0] * (self.years + 1)

        total_leasing_cost = self.asset_price * self.lease_coef
        down_payment = self.asset_price * self.down_payment_pct
        remaining_cost = total_leasing_cost - down_payment
        annual_lease_pmt = remaining_cost / self.years

        # Rok 0: Akontácia
        outflows[0] = down_payment
        tax_shields[0] = down_payment * self.tax_rate  # Akontácia ako náklad

        # Roky 1-5: Splátky leasingu idú priamo do daňových nákladov
        for t in range(1, self.years + 1):
            outflows[t] = annual_lease_pmt
            tax_shields[t] = annual_lease_pmt * self.tax_rate

        return outflows, tax_shields


# ---------------------------------------------------------
# 4. Vyhodnotenie modelu
# ---------------------------------------------------------
class InvestmentEvaluator:
    def __init__(self, asset_price: float, interest_rate: float = 0.065, lease_coef: float = 1.12, years: int = 5):
        self.asset_price = asset_price
        self.years = years

        # Reálne dáta z rozvahy firmy KLIMAKOM, s.r.o. k 31.12.2024 (v CZK)
        self.company_cash = 23550000.0          # Peněžní prostředky
        self.company_short_liab = 24675000.0    # Krátkodobé závazky
        self.company_total_debt = 26264000.0    # Cizí zdroje
        self.company_assets = 113204000.0       # Pasíva/Aktíva celkom

        self.options = [
            CashOption(asset_price, years=years),
            LoanOption(asset_price, interest_rate=interest_rate, years=years),
            LeasingOption(asset_price, lease_coef=lease_coef, years=years)
        ]

    def print_summary(self):
        print(f"\n========================================================")
        print(f"  POROVNANIE FINANCOVANIA PRE INVESTÍCIU: {self.asset_price:,.0f} CZK")
        print(f"========================================================")

        results = []
        for opt in self.options:
            npc, net_cf, outflows, shields = opt.calculate_npc()
            results.append((opt.name, npc))
            print(f" Varianta: {opt.name:<18} | Diskontované náklady (NPC): {npc:,.2f} CZK")

        results.sort(key=lambda x: x[1])
        print(f"--------------------------------------------------------")
        print(f" >>> NAJVÝHODNEJŠIA MOŽNOSŤ: {results[0][0]} (NPC: {results[0][1]:,.2f} CZK)")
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
        axs[0, 0].grid(axis='y', linestyle='--', alpha=0.6)
        for bar in bars1:
            h = bar.get_height()
            axs[0, 0].text(bar.get_x() + bar.get_width()/2., h + 3000, f"{h:,.0f} Kč", ha='center', va='bottom', fontsize=9, fontweight='bold')

        # -----------------------------------------------------
        # GRAF 2: Kumulatívny odtok peňazí (Cash Outflow v čase)
        # -----------------------------------------------------
        years_x = list(range(self.years + 1))
        for i, opt in enumerate(self.options):
            _, _, outflows, _ = opt.calculate_npc()
            # Výpočet kumulatívneho súčtu výdavkov
            cum_outflows = [sum(outflows[:t+1]) for t in range(len(outflows))]
            axs[0, 1].plot(years_x, cum_outflows, marker='o', label=opt.name, color=colors[i], linewidth=2)

        axs[0, 1].set_title("2. Kumulatívny odtok peňazí (Rok 0 až 5)", fontweight='bold')
        axs[0, 1].set_xlabel("Rok")
        axs[0, 1].set_ylabel("Kumulatívny výdavok (CZK)")
        axs[0, 1].legend()
        axs[0, 1].grid(True, linestyle='--', alpha=0.6)

        # -----------------------------------------------------
        # GRAF 3: Dopad na Pohotovú Likviditu (Cash Ratio)
        # -----------------------------------------------------
        initial_liquidity = (self.company_cash / self.company_short_liab) * 100
        liquidity_values = [initial_liquidity]

        # Výpočet likvidity po úhrade v Roku 0
        cash_after_cash = self.company_cash - self.asset_price
        cash_after_loan = self.company_cash - (self.asset_price * 0.20)
        cash_after_lease = self.company_cash - (self.asset_price * 0.20)

        liquidity_values.append((cash_after_cash / self.company_short_liab) * 100)
        liquidity_values.append((cash_after_loan / self.company_short_liab) * 100)
        liquidity_values.append((cash_after_lease / self.company_short_liab) * 100)

        labels_liq = ['Pôvodná', 'Hotovosť', 'Úver', 'Leasing']
        colors_liq = ['#95a5a6', '#e74c3c', '#3498db', '#2ecc71']

        bars3 = axs[1, 0].bar(labels_liq, liquidity_values, color=colors_liq)
        axs[1, 0].set_title("3. Pohotová Likvidita podniku v Roku 0 (%)", fontweight='bold')
        axs[1, 0].set_ylabel("Likvidita (%)")
        axs[1, 0].grid(axis='y', linestyle='--', alpha=0.6)
        for bar in bars3:
            h = bar.get_height()
            axs[1, 0].text(bar.get_x() + bar.get_width()/2., h + 0.5, f"{h:.2f} %", ha='center', va='bottom', fontsize=9, fontweight='bold')

        # -----------------------------------------------------
        # GRAF 4: Dopad na Mieru Zadlženosti (Debt Ratio)
        # -----------------------------------------------------
        initial_debt = (self.company_total_debt / self.company_assets) * 100
        debt_values = [initial_debt, initial_debt]  # Pôvodná a Hotovosť sú rovnaké

        # Úver zvyšuje cudzí kapitál aj bilanciu o úverovanú časť (80%)
        loan_amount = self.asset_price * 0.80
        new_debt_ratio = ((self.company_total_debt + loan_amount) / (self.company_assets + loan_amount)) * 100
        debt_values.append(new_debt_ratio)

        # Leasing zostáva mimo rozvahu
        debt_values.append(initial_debt)

        bars4 = axs[1, 1].bar(labels_liq, debt_values, color=colors_liq)
        axs[1, 1].set_title("4. Miera Zadlženosti podniku v Roku 0 (%)", fontweight='bold')
        axs[1, 1].set_ylabel("Zadlženosť (%)")
        axs[1, 1].grid(axis='y', linestyle='--', alpha=0.6)
        for bar in bars4:
            h = bar.get_height()
            axs[1, 1].text(bar.get_x() + bar.get_width()/2., h + 0.1, f"{h:.2f} %", ha='center', va='bottom', fontsize=9, fontweight='bold')

        plt.tight_layout()
        plt.show()

# ---------------------------------------------------------
# 5. SPÚŠŤACÍ KÓD (Interaktívna časť)
# ---------------------------------------------------------
if __name__ == "__main__":
    print("--- INŽINIERKA EKONÓMIA KALKULÁTOR ---")
    try:
        user_input = input("Zadajte obstarávaciu cenu vozidla/stroja v CZK (napr. 850000): ")
        price = float(user_input)

        evaluator = InvestmentEvaluator(price)
        evaluator.print_summary()
        evaluator.plot_dashboard()

    except InvalidPriceError as e:
        print(f"Chyba vstupu: {e}")
    except ValueError:
        print("Chyba: Zadaná hodnota musí byť číslo!")
