from sqlalchemy import Column, BigInteger, String, Text, Numeric, Integer, CheckConstraint
from app.database import Base

class Product(Base):
    __tablename__ = "products"

    product_id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    cost_price = Column(Numeric(10, 2), nullable=False)
    selling_price = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100))
    stock_available = Column(Integer, default=0)
    units_sold = Column(Integer, default=0)
    customer_rating = Column(Numeric(3, 2))
    demand_forecast = Column(Numeric(10, 2))
    optimized_price = Column(Numeric(10, 2))

    __table_args__ = (
        CheckConstraint('customer_rating >= 0 AND customer_rating <= 5', name='rating_range'),
    )
