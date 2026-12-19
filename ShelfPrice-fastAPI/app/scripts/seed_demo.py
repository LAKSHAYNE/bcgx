"""Create tables and seed a local demo account plus known products (idempotent).

    docker compose exec gateway python -m app.scripts.seed_demo

Local-only test data for the end-to-end smoke test (e2e/). Override with
DEMO_EMAIL / DEMO_PASSWORD; never point this at a real database.
"""
import os

from app.config import settings  # noqa: F401  (loads .env)
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.dashboard import Dashboard  # noqa: F401  (create_all makes its table)
from app.models.permission import Permission
from app.models.product import Product
from app.models.user import User

DEMO_EMAIL = os.getenv("DEMO_EMAIL", "demo@shelfprice.test")
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "demo-password-123")

PRODUCTS = [
    dict(name="Graftcode Demo Widget", description="Known product for the Graftcode e2e smoke test",
         cost_price=12.50, selling_price=49.99, category="Demo", stock_available=320, units_sold=275,
         customer_rating=4.6),
    dict(name="Eco Water Bottle", description="Insulated 750ml bottle", cost_price=6.00,
         selling_price=19.99, category="Outdoors", stock_available=540, units_sold=410, customer_rating=4.4),
    dict(name="Wireless Earbuds", description="Bluetooth 5.3, ANC", cost_price=22.00,
         selling_price=79.00, category="Electronics", stock_available=150, units_sold=180, customer_rating=4.2),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if not user:
            user = User(name="Demo User", email=DEMO_EMAIL, password=hash_password(DEMO_PASSWORD))
            db.add(user)
            db.commit()
            db.refresh(user)
        if not db.query(Permission).filter_by(user_id=user.id, permission_name="ADMIN").first():
            db.add(Permission(user_id=user.id, permission_name="ADMIN"))
        for p in PRODUCTS:
            if not db.query(Product).filter(Product.name == p["name"]).first():
                db.add(Product(**p))
        db.commit()
        print(f"seeded: user {DEMO_EMAIL} (ADMIN), {db.query(Product).count()} products")


if __name__ == "__main__":
    main()
