"""Checks prompt-generated SQL before it reaches ClickHouse.

The real enforcement is the ClickHouse reader user (read-only, SELECT on
shelfprice.* only, execution-time / row / memory caps). This guard rejects
anything that isn't a single SELECT over the analytics tables, so a bad plan
fails early with a readable message, and it caps the result size.
"""
import re

from app.analytics.schema import ALLOWED_TABLES, DATABASE
from app.services.errors import ValidationError

MAX_ROWS = 5000

_FORBIDDEN = re.compile(
    r"\b(insert|alter|drop|truncate|create|attach|detach|rename|optimize|grant|revoke|kill|system|"
    r"set|settings|use|delete|update|exchange|backup|restore|into\s+outfile)\b"
    r"|\b(file|url|remote|remoteSecure|cluster|clusterAllReplicas|s3|s3Cluster|hdfs|mysql|postgresql|"
    r"jdbc|odbc|mongodb|redis|sqlite|input|executable|dictionary|merge|azureBlobStorage|gcs)\s*\(",
    re.IGNORECASE,
)
_TABLE_REF = re.compile(r"\b(?:from|join)\s+([`\"]?[\w.]+[`\"]?)", re.IGNORECASE)


def _strip_literals(sql: str) -> str:
    sql = re.sub(r"'(?:[^'\\]|\\.)*'", "''", sql)  # string literals
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    # FROM inside EXTRACT(x FROM col) / TRIM(... FROM col) is not a table reference
    return re.sub(r"\b(extract|trim)\s*\(([^()]*?)\bfrom\b", r"\1(\2 _from_ ", sql, flags=re.IGNORECASE)


def check(sql: str) -> str:
    """Return the SQL ready to run (with a row cap), or raise ValidationError."""
    if not sql or not sql.strip():
        raise ValidationError("Empty query")
    sql = sql.strip().rstrip(";").strip()
    bare = _strip_literals(sql)
    if ";" in bare:
        raise ValidationError("Only one statement is allowed")
    if not re.match(r"^\s*(select|with)\b", bare, re.IGNORECASE):
        raise ValidationError("Only SELECT queries are allowed")
    if m := _FORBIDDEN.search(bare):
        raise ValidationError(f"Not allowed in analytics queries: {m.group(0).strip()}")

    # CTE names may appear after FROM/JOIN; everything else must be an analytics table.
    ctes = {c.lower() for c in re.findall(r"\b(\w+)\s+as\s*\(", bare, re.IGNORECASE)}
    for ref in _TABLE_REF.findall(bare):
        name = ref.strip('`"').lower()
        if name.startswith("("):
            continue
        table = name.split(".", 1)[1] if name.startswith(f"{DATABASE}.") else name
        if table not in ALLOWED_TABLES and table not in ctes:
            raise ValidationError(f"Unknown table: {ref}")

    return f"SELECT * FROM ({sql}) LIMIT {MAX_ROWS}"
