"""Prompt -> dashboard over the ClickHouse sales history.

Results are returned as JSON strings rather than nested data classes: a dashboard
is a list of widgets each with its own columns and rows, and a single JSON value
crosses Graftcode in one round trip instead of one call per field.
"""
import json
import math
import re
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from app.analytics import clickhouse, planner, sql_guard
from app.services.auth_service import require_user
from app.services.errors import ServiceError, ValidationError

WIDGET_KEYS = ("title", "chart", "sql", "x", "series", "format", "width", "note")
MAX_PROMPT = 2000


def _cell(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, float) and not math.isfinite(v):
        return None
    if isinstance(v, (UUID, bytes)):
        return str(v)
    return v


def run_sql(sql: str) -> dict:
    """Guard, run as the read-only ClickHouse user, return {columns, rows}."""
    safe = sql_guard.check(sql)
    try:
        result = clickhouse.reader().query(safe)
    except Exception as exc:  # ClickHouse errors: keep just "DB::Exception: <what went wrong>"
        text = " ".join(str(exc).split()) or exc.__class__.__name__
        m = re.search(r"DB::Exception: (.*?)(?: \(version [\d.]+|\. Stack trace|$)", text)
        raise ValidationError((m.group(1) if m else text)[:400]) from exc
    return {
        "columns": list(result.column_names),
        "rows": [[_cell(v) for v in row] for row in result.result_rows],
    }


def clean_spec(spec: dict) -> dict:
    """Keep only the plan (no data), with every expected field present."""
    widgets = []
    for w in spec.get("widgets") or []:
        w = {k: w.get(k) for k in WIDGET_KEYS}
        w["series"] = [str(s) for s in (w["series"] or [])]
        w["x"] = w["x"] or ""
        widgets.append(w)
    if not widgets:
        raise ValidationError("A dashboard needs at least one widget")
    return {"title": str(spec.get("title") or "Untitled dashboard")[:200],
            "summary": str(spec.get("summary") or ""), "widgets": widgets}


def execute(spec: dict) -> dict:
    """Run every widget's SQL. Failed widgets carry `error` instead of data."""
    out = clean_spec(spec)
    for w in out["widgets"]:
        try:
            w.update(run_sql(w["sql"]))
            missing = [c for c in ([w["x"]] if w["x"] else []) + w["series"] if c not in w["columns"]]
            if missing:
                raise ValidationError(f"query does not return column(s): {', '.join(missing)}")
            w["error"] = None
        except ServiceError as exc:
            w.update(columns=[], rows=[], error=exc.message)
    return out


def _with_repair(spec: dict, history: list) -> dict:
    result = execute(spec)
    failures = [w for w in result["widgets"] if w["error"]]
    if failures:
        result = execute(planner.repair(history, failures))
    return result


def _prompt(text: str) -> str:
    text = (text or "").strip()
    if not text:
        raise ValidationError("Describe what you want to analyse")
    if len(text) > MAX_PROMPT:
        raise ValidationError(f"Keep the prompt under {MAX_PROMPT} characters")
    return text


class AnalyticsService:
    @staticmethod
    def generate_dashboard(token: str, prompt: str) -> str:
        """Plan a dashboard from a natural-language prompt and run it. Returns JSON."""
        require_user(token)
        prompt = _prompt(prompt)
        spec, history = planner.plan(prompt)
        result = _with_repair(spec, history)
        result["prompt"] = prompt
        return json.dumps(result)

    @staticmethod
    def refine_dashboard(token: str, spec_json: str, instruction: str) -> str:
        """Change an existing dashboard with a follow-up prompt. Returns JSON."""
        require_user(token)
        spec, history = planner.refine(clean_spec(json.loads(spec_json)), _prompt(instruction))
        return json.dumps(_with_repair(spec, history))

    @staticmethod
    def run_dashboard(token: str, spec_json: str) -> str:
        """Re-run a dashboard plan's queries (no Claude call). Returns JSON."""
        require_user(token)
        return json.dumps(execute(json.loads(spec_json)))

    @staticmethod
    def run_query(token: str, sql: str) -> str:
        """Run one read-only SELECT against the analytics tables. Returns JSON {columns, rows}."""
        require_user(token)
        return json.dumps(run_sql(sql))

    @staticmethod
    def data_overview(token: str) -> str:
        """Size and date range of the analytics data. Returns JSON."""
        require_user(token)
        r = run_sql("SELECT count() AS sales_rows, uniqExact(product_id) AS products, "
                    "min(event_time) AS first_sale, max(event_time) AS last_sale, "
                    "round(sum(revenue), 2) AS revenue FROM sales")
        return json.dumps(dict(zip(r["columns"], r["rows"][0])))
