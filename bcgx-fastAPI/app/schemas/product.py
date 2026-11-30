from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal


class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    cost_price: Decimal = Field(..., max_digits=10, decimal_places=2)
    selling_price: Decimal = Field(..., max_digits=10, decimal_places=2)
    category: Optional[str] = None
    stock_available: Optional[int] = 0
    units_sold: Optional[int] = 0
    customer_rating: Optional[Decimal] = Field(None, max_digits=3, decimal_places=2)
    demand_forecast: Optional[Decimal] = Field(None, max_digits=10, decimal_places=2)
    optimized_price: Optional[Decimal] = Field(None, max_digits=10, decimal_places=2)

class ProductCreate(ProductBase):
    pass


class ProductUpdate(ProductBase):
    pass


class ProductOut(ProductBase):
    product_id: int

    class Config:
        orm_mode = True

class ProductsForcastReq(BaseModel):
    products_name: list[str]
