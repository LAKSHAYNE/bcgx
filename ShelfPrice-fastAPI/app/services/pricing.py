"""Pricing engine: demand forecast + price optimisation (pure math, no DB).

Exposed over Graftcode via graft/shelfprice_services.py.
"""


class PricingEngine:
    @staticmethod
    def calculate_forecast(
        units_sold: int,
        selling_price: float,
        stock_available: int,
        months: int = 1,
        elasticity: float = -1.2,
        historical_price: float = 0.0,
    ) -> int:
        """Forecast demand, capped at available stock.

        historical_price <= 0 means "same as selling_price".
        """
        if historical_price <= 0:
            historical_price = selling_price
        avg_sales = units_sold / months
        adj_demand = avg_sales * (selling_price / historical_price) ** elasticity
        forecast = min(adj_demand, stock_available)
        return round(forecast)

    @staticmethod
    def optimize_price(
        demand_forecast: float,
        current_price: float,
        elasticity: float = -1.2,
        search_range: float = 0.2,
    ) -> float:
        """Revenue-maximising price within +/- search_range of current price."""
        best_price = current_price
        best_revenue = 0.0

        for pct_change in [x / 100 for x in range(int(-search_range * 100), int(search_range * 100) + 1)]:
            trial_price = current_price * (1 + pct_change)
            predicted_demand = demand_forecast * (trial_price / current_price) ** elasticity
            revenue = trial_price * predicted_demand

            if revenue > best_revenue:
                best_revenue = revenue
                best_price = trial_price

        return round(best_price, 2)
