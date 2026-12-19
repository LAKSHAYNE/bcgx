"""ClickHouse schema for ShelfPrice analytics, plus the description Claude sees.

Keep SCHEMA_FOR_PROMPT in step with the DDL: it is the only thing the planner
knows about the data, and the SQL guard only allows the tables listed here.
"""

DATABASE = "shelfprice"

DDL = [
    f"CREATE DATABASE IF NOT EXISTS {DATABASE}",
    f"""
    CREATE TABLE IF NOT EXISTS {DATABASE}.products
    (
        product_id  UInt32,
        name        String,
        category    LowCardinality(String),
        brand       LowCardinality(String),
        base_price  Float64,
        unit_cost   Float64,
        launched_on Date
    )
    ENGINE = ReplacingMergeTree
    ORDER BY product_id
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {DATABASE}.sales
    (
        order_id     UInt64,
        event_time   DateTime,
        product_id   UInt32,
        product_name LowCardinality(String),
        category     LowCardinality(String),
        brand        LowCardinality(String),
        region       LowCardinality(String),
        channel      LowCardinality(String),
        customer_id  UInt32,
        units        UInt16,
        list_price   Float64,
        discount_pct Float64,
        unit_price   Float64,
        unit_cost    Float64,
        revenue      Float64,
        margin       Float64,
        is_returned  UInt8
    )
    ENGINE = MergeTree
    PARTITION BY toYYYYMM(event_time)
    ORDER BY (category, product_id, event_time)
    """,
]

ALLOWED_TABLES = {"sales", "products"}

SCHEMA_FOR_PROMPT = """\
ClickHouse database `shelfprice` (use unqualified table names). All money is USD.

TABLE sales  -- one row per order line; millions of rows over the last 3 years
  order_id      UInt64
  event_time    DateTime            -- when the order was placed
  product_id    UInt32              -- joins products.product_id
  product_name  LowCardinality(String)
  category      LowCardinality(String)   -- e.g. Electronics, Outdoors, Home, Beauty, Toys, Grocery, Apparel, Sports, Office, Pet, Kitchen, Garden, Demo
  brand         LowCardinality(String)
  region        LowCardinality(String)   -- North America, Europe, Asia Pacific, Latin America, Middle East, Africa
  channel       LowCardinality(String)   -- Online, Retail Store, Marketplace, Wholesale
  customer_id   UInt32
  units         UInt16              -- quantity in this line
  list_price    Float64             -- shelf price per unit at that time (prices change over time)
  discount_pct  Float64             -- 0, 0.1, 0.2, 0.3 or 0.4, promotion discount applied
  unit_price    Float64             -- list_price * (1 - discount_pct), what the customer paid per unit
  unit_cost     Float64             -- cost per unit
  revenue       Float64             -- unit_price * units
  margin        Float64             -- (unit_price - unit_cost) * units
  is_returned   UInt8               -- 1 if the line was returned

TABLE products  -- one row per product (a few hundred)
  product_id  UInt32
  name        String
  category    LowCardinality(String)
  brand       LowCardinality(String)
  base_price  Float64   -- reference shelf price
  unit_cost   Float64
  launched_on Date
"""
