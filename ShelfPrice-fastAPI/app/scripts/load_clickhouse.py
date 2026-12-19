"""Create the ClickHouse schema and fill it with generated sales history.

    docker compose exec gateway python -m app.scripts.load_clickhouse --rows 10000000

Products: the catalogue in Postgres (if reachable) plus a generated catalogue of a
few hundred more. Sales: generated inside ClickHouse from numbers(), in batches, so
tens of millions of rows load in a minute or two without passing through Python.
Prices move over time and demand responds to price (per-category elasticity),
seasonality and promotions, so price/demand analysis has a real signal to find.

--reset drops and recreates the tables first. Without it, rows are appended.
"""
import argparse
import random
import time
from datetime import date, timedelta

from app.analytics import clickhouse
from app.analytics.schema import DATABASE, DDL

CATEGORIES = {
    # category: (nouns, price range, elasticity)
    "Electronics": (["Earbuds", "Speaker", "Charger", "Smartwatch", "Keyboard", "Webcam", "Power Bank"], (19, 299), -1.6),
    "Outdoors": (["Water Bottle", "Tent", "Backpack", "Headlamp", "Camp Chair"], (12, 249), -1.1),
    "Home": (["Lamp", "Throw Blanket", "Candle", "Picture Frame", "Storage Bin"], (8, 129), -1.3),
    "Beauty": (["Serum", "Moisturizer", "Shampoo", "Lip Balm", "Face Mask"], (5, 79), -0.9),
    "Toys": (["Puzzle", "Building Set", "Plush Bear", "RC Car", "Board Game"], (9, 119), -1.4),
    "Grocery": (["Coffee Beans", "Olive Oil", "Granola", "Green Tea", "Dark Chocolate"], (3, 29), -0.7),
    "Apparel": (["T-Shirt", "Hoodie", "Socks", "Rain Jacket", "Cap"], (9, 159), -1.5),
    "Sports": (["Yoga Mat", "Dumbbell Set", "Jump Rope", "Running Belt", "Foam Roller"], (9, 199), -1.2),
    "Office": (["Notebook", "Desk Organizer", "Gel Pens", "Monitor Stand", "Planner"], (4, 89), -1.0),
    "Pet": (["Dog Treats", "Cat Toy", "Pet Bed", "Leash", "Litter"], (5, 99), -0.8),
    "Kitchen": (["Chef Knife", "Cutting Board", "Blender", "Cast Iron Pan", "Kettle"], (12, 199), -1.2),
    "Garden": (["Planter", "Pruning Shears", "Hose", "Seed Kit", "Watering Can"], (6, 89), -1.1),
}
BRANDS = ["Northwind", "Acme", "Lumen", "Evergreen", "Brightside", "Kestrel", "Nimbus", "Harbor", "Solace", "Vertex"]
REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East", "Africa"]
REGION_WEIGHTS = [34, 27, 22, 9, 5, 3]
CHANNELS = ["Online", "Retail Store", "Marketplace", "Wholesale"]
CHANNEL_WEIGHTS = [45, 30, 20, 5]


def _postgres_products():
    try:
        from app.database import SessionLocal
        from app.models.product import Product
        with SessionLocal() as db:
            return [(p.product_id, p.name, p.category or "Demo", float(p.selling_price), float(p.cost_price))
                    for p in db.query(Product).all()]
    except Exception as exc:  # Postgres is optional for the loader
        print(f"postgres catalogue skipped: {exc.__class__.__name__}")
        return []


def build_products(seed: int):
    rng = random.Random(seed)
    rows, today = [], date.today()
    for pid, name, category, price, cost in _postgres_products():
        rows.append((pid, name, category, "ShelfPrice", price, cost, today - timedelta(days=1100)))
    pid = 1000
    for category, (nouns, (lo, hi), _) in CATEGORIES.items():
        for noun in nouns:
            for brand in rng.sample(BRANDS, 4):
                pid += 1
                price = round(rng.uniform(lo, hi), 2) - 0.01 if hi > 20 else round(rng.uniform(lo, hi), 2)
                cost = round(price * rng.uniform(0.3, 0.65), 2)
                launched = today - timedelta(days=rng.randint(30, 1500))
                rows.append((pid, f"{brand} {noun}", category, brand, max(price, 1.0), cost, launched))
    return rows


def _weighted(names, weights, salt):
    """SQL expression picking one of names by weight, deterministic per order number."""
    r, acc, parts = f"(cityHash64(number, {salt}) % {sum(weights)})", 0, []
    for name, w in zip(names[:-1], weights[:-1]):
        acc += w
        parts.append(f"{r} < {acc}, '{name}'")
    return f"multiIf({', '.join(parts)}, '{names[-1]}')"


def insert_sales(ch, product_ids, rows: int, offset: int, days: int):
    elasticity = "multiIf(" + ", ".join(f"p.category = '{c}', {e}" for c, (_, _, e) in CATEGORIES.items()) + ", -1.2)"
    start = int(time.time()) - days * 86400
    ids = "[" + ",".join(str(i) for i in product_ids) + "]"
    ch.command(f"""
    INSERT INTO {DATABASE}.sales
    WITH
        n.t AS t,
        -- price drifts +/-15% per product over the year, with a 4-month cycle on top
        p.base_price * (1 + 0.10 * sin(p.product_id + toRelativeMonthNum(t) / 2.0)
                          + 0.05 * sin(toRelativeMonthNum(t) * 1.6)) AS lp,
        if(n.promo < 14, [0.1, 0.2, 0.3, 0.4][1 + n.promo % 4], 0) AS disc,
        lp * (1 - disc) AS up,
        -- seasonality: Q4 peak, small summer bump; Toys/Electronics peak harder in Nov-Dec
        (1 + 0.25 * sin((toDayOfYear(t) - 80) * 2 * pi() / 365)
           + if(toMonth(t) IN (11, 12), if(p.category IN ('Toys', 'Electronics'), 0.9, 0.35), 0)) AS season,
        pow(up / p.base_price, {elasticity}) AS price_effect,
        greatest(1, toUInt16(round(-log(1 - n.u) * 1.6 * season * price_effect))) AS qty
    SELECT
        n.number + {offset} AS order_id,
        t AS event_time,
        p.product_id, p.name, p.category, p.brand,
        n.region, n.channel,
        toUInt32(1 + cityHash64(n.number, 3) % 750000) AS customer_id,
        qty AS units,
        round(lp, 2) AS list_price,
        disc AS discount_pct,
        round(up, 2) AS unit_price,
        p.unit_cost,
        round(up * qty, 2) AS revenue,
        round((up - p.unit_cost) * qty, 2) AS margin,
        (cityHash64(n.number, 7) % 100) < if(n.channel = 'Marketplace', 6, 3) AS is_returned
    FROM
    (
        SELECT number,
               -- sqrt() skews orders towards recent dates: the business grows over time
               toDateTime({start} + toUInt32({days * 86400} * sqrt(cityHash64(number, 1) % 1000000 / 1000000.0))) AS t,
               arrayElement({ids}, 1 + cityHash64(number, 0) % {len(product_ids)}) AS pid,
               cityHash64(number, 4) % 100000 / 100000.0 AS u,
               cityHash64(number, 5) % 100 AS promo,
               {_weighted(REGIONS, REGION_WEIGHTS, 2)} AS region,
               {_weighted(CHANNELS, CHANNEL_WEIGHTS, 6)} AS channel
        FROM numbers({offset}, {rows})
    ) AS n
    INNER JOIN (SELECT * FROM {DATABASE}.products FINAL) AS p ON p.product_id = n.pid
    """, settings={"max_execution_time": 0})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=10_000_000)
    ap.add_argument("--batch", type=int, default=2_000_000)
    ap.add_argument("--days", type=int, default=3 * 365)
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    ch = clickhouse.writer()
    if args.reset:
        for table in ("sales", "products"):
            ch.command(f"DROP TABLE IF EXISTS {DATABASE}.{table}")
    for stmt in DDL:
        ch.command(stmt)

    if args.reset or ch.command(f"SELECT count() FROM {DATABASE}.products") == 0:
        products = build_products(args.seed)
        ch.insert(f"{DATABASE}.products", products,
                  column_names=["product_id", "name", "category", "brand", "base_price", "unit_cost", "launched_on"])
        print(f"products: {len(products)}")

    product_ids = [r[0] for r in ch.query(f"SELECT product_id FROM {DATABASE}.products FINAL ORDER BY product_id").result_rows]
    existing = int(ch.command(f"SELECT count() FROM {DATABASE}.sales"))
    offset = int(ch.command(f"SELECT max(order_id) + 1 FROM {DATABASE}.sales")) if existing else 0
    done, t0 = 0, time.time()
    while done < args.rows:
        n = min(args.batch, args.rows - done)
        insert_sales(ch, product_ids, n, offset + done, args.days)
        done += n
        print(f"  {done:,}/{args.rows:,}", flush=True)
    print(f"sales: +{done:,} rows in {time.time() - t0:.1f}s, total "
          f"{int(ch.command(f'SELECT count() FROM {DATABASE}.sales')):,}")


if __name__ == "__main__":
    main()
