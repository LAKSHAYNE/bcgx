from typing import List, Optional

from app.database import SessionLocal
from app.models.product import Product
from app.services.auth_service import require_user
from app.services.dto import ProductData
from app.services.errors import NotFoundError
from app.services.pricing import PricingEngine

_FIELDS = (
    "name", "description", "cost_price", "selling_price", "category", "stock_available",
    "units_sold", "customer_rating", "demand_forecast", "optimized_price",
)


def _get_or_404(db, product_id: int) -> Product:
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if not product:
        raise NotFoundError("Product not found")
    return product


class ProductService:
    """Product CRUD + forecasting. Every method takes the caller's JWT as `token`."""

    @staticmethod
    def list_products(token: str) -> List[ProductData]:
        require_user(token)
        with SessionLocal() as db:
            return [ProductData.from_row(p) for p in db.query(Product).all()]

    @staticmethod
    def get_product(token: str, product_id: int) -> ProductData:
        require_user(token)
        with SessionLocal() as db:
            return ProductData.from_row(_get_or_404(db, product_id))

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
        require_user(token)
        values = dict(locals())
        with SessionLocal() as db:
            product = Product(**{k: values[k] for k in _FIELDS})
            db.add(product)
            db.commit()
            db.refresh(product)
            return ProductData.from_row(product)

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
        """Partial update: arguments left as None are not changed."""
        require_user(token)
        values = dict(locals())
        with SessionLocal() as db:
            product = _get_or_404(db, product_id)
            for key in _FIELDS:
                if values[key] is not None:
                    setattr(product, key, values[key])
            db.commit()
            db.refresh(product)
            return ProductData.from_row(product)

    @staticmethod
    def delete_product(token: str, product_id: int) -> bool:
        require_user(token)
        with SessionLocal() as db:
            db.delete(_get_or_404(db, product_id))
            db.commit()
        return True

    @staticmethod
    def demand_forecast(token: str, product_names: List[str]) -> List[ProductData]:
        """Forecast demand and optimal price for the named products.

        Results are computed on the fly and not saved, same as the original endpoint.
        """
        require_user(token)
        with SessionLocal() as db:
            rows = db.query(Product).filter(Product.name.in_(product_names)).all()
            if not rows:
                raise NotFoundError("Product not found")
            results = [ProductData.from_row(p) for p in rows]

        for p in results:  # each row is one month of data
            p.demand_forecast = float(PricingEngine.calculate_forecast(
                units_sold=p.units_sold,
                selling_price=p.selling_price,
                stock_available=p.stock_available,
                months=1,
            ))
            p.optimized_price = PricingEngine.optimize_price(
                demand_forecast=p.demand_forecast,
                current_price=p.selling_price,
            )
        return results
