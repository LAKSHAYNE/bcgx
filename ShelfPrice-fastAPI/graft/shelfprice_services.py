"""Graftcode entry module: everything public here becomes callable from any runtime.

Graftcode Gateway runs it with `gg --modules ./graft/`. Each class just delegates to
app/services, the same code FastAPI uses, so REST and Graft never diverge.

Classes are defined here instead of re-exported so the Gateway's analyser sees
them as declared in this module. That includes the returned data classes: if they
were returned as app.services.dto types, the generated client would import them from
a separate "@graft/pypi-app" package, which the Gateway doesn't publish.
Keep arguments and return types to primitives and these data classes.
"""
import os
import sys
from dataclasses import asdict, dataclass
from typing import List, Optional

# Make the FastAPI `app` package importable when the Gateway loads this file.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.analytics_service import AnalyticsService as _Analytics  # noqa: E402
from app.services.auth_service import AuthService as _Auth  # noqa: E402
from app.services.dashboard_service import DashboardService as _Dash  # noqa: E402
from app.services.permission_service import PermissionService as _Perm  # noqa: E402
from app.services.pricing import PricingEngine as _Pricing  # noqa: E402
from app.services.product_service import ProductService as _Product  # noqa: E402
from app.services.user_service import UserService as _User  # noqa: E402


# Standalone copies of app/services/dto.py. Don't subclass them: the generator then
# emits `class X extends X` in JS. _as() fails loudly if the fields drift apart.
@dataclass
class ProductData:
    product_id: int
    name: str
    description: Optional[str]
    cost_price: float
    selling_price: float
    category: Optional[str]
    stock_available: int
    units_sold: int
    customer_rating: Optional[float]
    demand_forecast: Optional[float]
    optimized_price: Optional[float]


@dataclass
class UserData:
    id: int
    name: str
    email: str
    created_at: Optional[str]
    updated_at: Optional[str]


@dataclass
class PermissionData:
    id: int
    user_id: int
    permission_name: str
    created_at: Optional[str]


@dataclass
class DashboardData:
    id: int
    title: str
    prompt: str
    owner_id: int
    owner_name: str
    is_owner: bool
    shared: bool
    widget_count: int
    created_at: Optional[str]
    updated_at: Optional[str]


def _as(cls, obj):
    """Re-wrap a service-layer DTO as this module's data class."""
    return cls(**asdict(obj))


class AuthService:
    @staticmethod
    def login(email: str, password: str) -> str:
        return _Auth.login(email, password)

    @staticmethod
    def is_token_valid(token: str) -> bool:
        return _Auth.is_token_valid(token)


class UserService:
    @staticmethod
    def create_user(name: str, email: str, password: str) -> UserData:
        return _as(UserData, _User.create_user(name, email, password))


class PermissionService:
    @staticmethod
    def add_permission(token: str, user_id: int, permission_name: str) -> PermissionData:
        """Caller's token must belong to a user with ADMIN."""
        return _as(PermissionData, _Perm.add_permission(token, user_id, permission_name))


class ProductService:
    @staticmethod
    def list_products(token: str) -> List[ProductData]:
        return [_as(ProductData, p) for p in _Product.list_products(token)]

    @staticmethod
    def get_product(token: str, product_id: int) -> ProductData:
        return _as(ProductData, _Product.get_product(token, product_id))

    @staticmethod
    def create_product(
        token: str,
        name: str,
        cost_price: float,
        selling_price: float,
        description: Optional[str] = None,
        category: Optional[str] = None,
        stock_available: int = 0,
        units_sold: int = 0,
        customer_rating: Optional[float] = None,
        demand_forecast: Optional[float] = None,
        optimized_price: Optional[float] = None,
    ) -> ProductData:
        return _as(ProductData, _Product.create_product(
            token, name, cost_price, selling_price, description, category,
            stock_available, units_sold, customer_rating, demand_forecast, optimized_price,
        ))

    @staticmethod
    def update_product(
        token: str,
        product_id: int,
        name: Optional[str] = None,
        cost_price: Optional[float] = None,
        selling_price: Optional[float] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        stock_available: Optional[int] = None,
        units_sold: Optional[int] = None,
        customer_rating: Optional[float] = None,
        demand_forecast: Optional[float] = None,
        optimized_price: Optional[float] = None,
    ) -> ProductData:
        return _as(ProductData, _Product.update_product(
            token, product_id, name, cost_price, selling_price, description, category,
            stock_available, units_sold, customer_rating, demand_forecast, optimized_price,
        ))

    @staticmethod
    def delete_product(token: str, product_id: int) -> bool:
        return _Product.delete_product(token, product_id)

    @staticmethod
    def demand_forecast(token: str, product_names: List[str]) -> List[ProductData]:
        return [_as(ProductData, p) for p in _Product.demand_forecast(token, product_names)]


class PricingEngine:
    """Pure math, no DB and no token. Also handy as an MCP tool for agents."""

    @staticmethod
    def calculate_forecast(
        units_sold: int,
        selling_price: float,
        stock_available: int,
        months: int = 1,
        elasticity: float = -1.2,
        historical_price: float = 0.0,
    ) -> int:
        return _Pricing.calculate_forecast(
            units_sold, selling_price, stock_available, months, elasticity, historical_price
        )

    @staticmethod
    def optimize_price(
        demand_forecast: float,
        current_price: float,
        elasticity: float = -1.2,
        search_range: float = 0.2,
    ) -> float:
        return _Pricing.optimize_price(demand_forecast, current_price, elasticity, search_range)


class AnalyticsService:
    """Prompt -> dashboard over the ClickHouse sales history. Results are JSON strings:
    {title, summary, widgets: [{title, chart, sql, x, series, format, width, note,
    columns, rows, error}]}."""

    @staticmethod
    def generate_dashboard(token: str, prompt: str) -> str:
        return _Analytics.generate_dashboard(token, prompt)

    @staticmethod
    def refine_dashboard(token: str, spec_json: str, instruction: str) -> str:
        return _Analytics.refine_dashboard(token, spec_json, instruction)

    @staticmethod
    def run_dashboard(token: str, spec_json: str) -> str:
        return _Analytics.run_dashboard(token, spec_json)

    @staticmethod
    def run_query(token: str, sql: str) -> str:
        """One read-only SELECT over the `sales` and `products` tables."""
        return _Analytics.run_query(token, sql)

    @staticmethod
    def data_overview(token: str) -> str:
        return _Analytics.data_overview(token)


class DashboardService:
    """Saved dashboards: private to the owner unless shared with every signed-in user."""

    @staticmethod
    def save_dashboard(token: str, title: str, prompt: str, spec_json: str, shared: bool = False) -> DashboardData:
        return _as(DashboardData, _Dash.save_dashboard(token, title, prompt, spec_json, shared))

    @staticmethod
    def update_dashboard(token: str, dashboard_id: int, title: Optional[str] = None,
                         spec_json: Optional[str] = None) -> DashboardData:
        return _as(DashboardData, _Dash.update_dashboard(token, dashboard_id, title, spec_json))

    @staticmethod
    def list_dashboards(token: str) -> List[DashboardData]:
        return [_as(DashboardData, d) for d in _Dash.list_dashboards(token)]

    @staticmethod
    def open_dashboard(token: str, dashboard_id: int) -> str:
        """Saved plan with fresh data, as JSON."""
        return _Dash.open_dashboard(token, dashboard_id)

    @staticmethod
    def set_shared(token: str, dashboard_id: int, shared: bool) -> DashboardData:
        return _as(DashboardData, _Dash.set_shared(token, dashboard_id, shared))

    @staticmethod
    def delete_dashboard(token: str, dashboard_id: int) -> bool:
        return _Dash.delete_dashboard(token, dashboard_id)
