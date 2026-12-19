"""Plain data models returned by the service layer.

Only primitive fields (str/int/float/None). Graftcode rejects framework types
(SQLAlchemy rows, Decimal, datetime) when it generates Graft packages, so
numbers are floats and timestamps are ISO-8601 strings.
"""
import json
from dataclasses import dataclass, asdict
from typing import Optional


def _f(value) -> Optional[float]:
    return None if value is None else float(value)


def _iso(value) -> Optional[str]:
    return None if value is None else value.isoformat()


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

    @staticmethod
    def from_row(p) -> "ProductData":
        return ProductData(
            product_id=p.product_id,
            name=p.name,
            description=p.description,
            cost_price=_f(p.cost_price),
            selling_price=_f(p.selling_price),
            category=p.category,
            stock_available=p.stock_available or 0,
            units_sold=p.units_sold or 0,
            customer_rating=_f(p.customer_rating),
            demand_forecast=_f(p.demand_forecast),
            optimized_price=_f(p.optimized_price),
        )


@dataclass
class UserData:
    id: int
    name: str
    email: str
    created_at: Optional[str]
    updated_at: Optional[str]

    @staticmethod
    def from_row(u) -> "UserData":
        return UserData(u.id, u.name, u.email, _iso(u.created_at), _iso(u.updated_at))


@dataclass
class PermissionData:
    id: int
    user_id: int
    permission_name: str
    created_at: Optional[str]

    @staticmethod
    def from_row(p) -> "PermissionData":
        return PermissionData(p.id, p.user_id, p.permission_name, _iso(p.created_at))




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

    @staticmethod
    def from_row(d, owner_name: str, is_owner: bool) -> "DashboardData":
        return DashboardData(
            d.id, d.title, d.prompt, d.owner_id, owner_name, is_owner, bool(d.shared),
            len(json.loads(d.spec).get("widgets", [])), _iso(d.created_at), _iso(d.updated_at),
        )


__all__ = ["ProductData", "UserData", "PermissionData", "DashboardData", "asdict"]
