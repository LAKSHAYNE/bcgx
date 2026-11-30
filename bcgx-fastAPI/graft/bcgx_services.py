"""Graftcode entry module: everything public here becomes callable from any runtime.

Graftcode Gateway runs it with `gg --modules ./graft/`. Each class just delegates to
app/services, the same code FastAPI uses, so REST and Graft never diverge.

Classes are defined here instead of re-exported so the Gateway's analyser sees
them as declared in this module. Keep arguments and return types to primitives
and the plain dataclasses in app/services/dto.py.
"""
import os
import sys
from typing import List, Optional

# Make the FastAPI `app` package importable when the Gateway loads this file.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.auth_service import AuthService as _Auth  # noqa: E402
from app.services.dto import PermissionData, ProductData, UserData  # noqa: E402
from app.services.permission_service import PermissionService as _Perm  # noqa: E402
from app.services.pricing import PricingEngine as _Pricing  # noqa: E402
from app.services.product_service import ProductService as _Product  # noqa: E402
from app.services.user_service import UserService as _User  # noqa: E402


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
        return _User.create_user(name, email, password)


class PermissionService:
    @staticmethod
    def add_permission(token: str, user_id: int, permission_name: str) -> PermissionData:
        """Caller's token must belong to a user with ADMIN."""
        return _Perm.add_permission(token, user_id, permission_name)


class ProductService:
    @staticmethod
    def list_products(token: str) -> List[ProductData]:
        return _Product.list_products(token)

    @staticmethod
    def get_product(token: str, product_id: int) -> ProductData:
        return _Product.get_product(token, product_id)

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
        return _Product.create_product(
            token, name, cost_price, selling_price, description, category,
            stock_available, units_sold, customer_rating, demand_forecast, optimized_price,
        )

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
        return _Product.update_product(
            token, product_id, name, cost_price, selling_price, description, category,
            stock_available, units_sold, customer_rating, demand_forecast, optimized_price,
        )

    @staticmethod
    def delete_product(token: str, product_id: int) -> bool:
        return _Product.delete_product(token, product_id)

    @staticmethod
    def demand_forecast(token: str, product_names: List[str]) -> List[ProductData]:
        return _Product.demand_forecast(token, product_names)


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
