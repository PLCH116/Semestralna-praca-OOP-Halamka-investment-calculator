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
        """Vypíše error v prípade zabudnotia implementácie výpočtu CF v dcérskych triedach"""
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
# 3. DCÉRSKA TRIEDA (Nákup za hotovosť)
# ---------------------------------------------------------
class CashOption(FinancingOption):
    def __init__(self, asset_price: float, tax_rate: float = 0.21, discount_rate: float = 0.08, years: int = 5):
        super().__init__("Nákup za hotovosť", asset_price, tax_rate, discount_rate, years)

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


# ---------------------------------------------------------
# 4. TEST VÝPOČTU
# ---------------------------------------------------------
if __name__ == "__main__":
    print("--- TEST MODELU (Nákup za hotové) ---")
    try:
        user_input = input("Zadajte obstarávaciu cenu vozidla/stroja v CZK (napr. 850000): ")
        price = float(user_input)

        cash_option = CashOption(price)
        npc, net_cf, outflows, shields = cash_option.calculate_npc()

        print(f"\nVarianta: {cash_option.name}")
        print(f"Obstarávacia cena: {cash_option.asset_price:,.2f} CZK")
        print(f"Diskontované náklady (NPC): {npc:,.2f} CZK")
    except InvalidPriceError as e:
        print(f"Chyba vstupu: {e}")
    except ValueError:
        print("Chyba: Zadaná hodnota musí byť číslo!")
