"""Prompt -> dashboard spec, written by Claude.

Claude only plans: it returns a title and a list of widgets, each with one
ClickHouse SELECT and how to chart it. The service runs the SQL (read-only)
and, if some queries fail, sends the errors back once for a corrected plan.
"""
import json
import os
from datetime import date

import anthropic

from app.analytics.schema import SCHEMA_FOR_PROMPT
from app.config import settings
from app.services.errors import ServiceError, ValidationError

CHARTS = ["kpi", "line", "area", "bar", "stacked_bar", "horizontal_bar", "pie", "doughnut", "table"]

SPEC_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "widgets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "chart": {"type": "string", "enum": CHARTS},
                    "sql": {"type": "string"},
                    "x": {"type": "string"},
                    "series": {"type": "array", "items": {"type": "string"}},
                    "format": {"type": "string", "enum": ["number", "currency", "percent"]},
                    "width": {"type": "string", "enum": ["full", "half", "third"]},
                    "note": {"type": "string"},
                },
                "required": ["title", "chart", "sql", "x", "series", "format", "width", "note"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "summary", "widgets"],
    "additionalProperties": False,
}

SYSTEM = f"""\
You design analytics dashboards for ShelfPrice, a retail price-optimisation tool.
A user describes what they want to analyse; you return a dashboard plan as JSON.
Every widget has exactly one ClickHouse SQL query that is run read-only against this data:

{SCHEMA_FOR_PROMPT}
How to write each widget:
- `sql`: a single ClickHouse SELECT (WITH is fine). Only the tables above, no table
  functions, no SETTINGS, no trailing semicolon. Aggregate in SQL: charts get at most
  ~400 rows, tables at most 100. Round money to 2 decimals and ratios to 4.
- Name result columns in snake_case. `x` is the column for the category or time axis;
  `series` lists the numeric columns to plot. Every name in `x` and `series` must be a
  column the query returns.
- Time series: bucket with toStartOfDay / toStartOfWeek / toStartOfMonth, return the
  bucket as a Date, ORDER BY it ascending. Pick a bucket that gives 12-200 points.
- `kpi`: the query returns exactly one row; `series` holds 1-3 value columns; `x` is "".
- `table`: `x` is "" and `series` lists the columns to show, in order.
- pie / doughnut: at most 8 slices (group the rest as 'Other'); one series.
- stacked_bar / multi-series line: return long data pivoted wide (one column per series),
  at most 8 series.
- `format` describes the series values. `width` is "third" for KPIs, "half" or "full" for charts.
- `note`: one short sentence on how to read the widget, or "".

Make 4-8 widgets: usually 2-4 KPIs first, then the charts that answer the request,
then a detail table if useful. Interpret vague requests sensibly for a retailer
(revenue, units, margin, discounts, returns, price vs demand). Relative dates
("last quarter", "this year") are relative to today's date, given with the request.
`title` is short; `summary` is one or two sentences saying what the dashboard shows.
"""


_NO_CREDENTIALS = "Prompt dashboards need Claude API credentials on the server (set ANTHROPIC_API_KEY)."


def _client() -> anthropic.Anthropic:
    # The SDK only notices missing credentials when it sends the request, with a
    # message that means nothing to a dashboard user; check up front instead.
    if not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN") or os.getenv("ANTHROPIC_PROFILE")):
        raise ServiceError(_NO_CREDENTIALS)
    return anthropic.Anthropic()


def _ask(messages: list) -> tuple[dict, list]:
    """One planning call. Returns (spec, assistant content to append for a follow-up)."""
    try:
        response = _client().beta.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=16000,
            system=SYSTEM,
            messages=messages,
            thinking={"type": "adaptive"},
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SPEC_SCHEMA}},
            cache_control={"type": "ephemeral"},  # the long system prompt is identical on every call
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # on a policy decline, retry on a fallback model in the same call
        )
    except anthropic.AuthenticationError as exc:
        raise ServiceError("The server's Claude API key was rejected.") from exc
    except anthropic.RateLimitError as exc:
        raise ServiceError("Claude is rate limited right now; try again in a minute.") from exc
    except anthropic.APIStatusError as exc:
        raise ServiceError(f"Claude API error ({exc.status_code}): {exc.message}") from exc
    except anthropic.APIConnectionError as exc:
        raise ServiceError("Could not reach the Claude API from the server.") from exc

    if response.stop_reason == "refusal":
        raise ValidationError("That request was declined. Try describing the analysis differently.")
    if response.stop_reason == "max_tokens":
        raise ServiceError("The dashboard plan was too long; ask for fewer widgets.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if not text:
        raise ServiceError("Claude returned no dashboard plan.")
    return json.loads(text), response.content


def _request(prompt: str) -> str:
    return f"Today's date: {date.today().isoformat()}\n\nRequest: {prompt.strip()}"


def plan(prompt: str):
    messages = [{"role": "user", "content": _request(prompt)}]
    spec, content = _ask(messages)
    return spec, messages + [{"role": "assistant", "content": content}]


def refine(spec: dict, instruction: str):
    current = json.dumps({k: spec[k] for k in ("title", "summary", "widgets")}, indent=1)
    messages = [{"role": "user", "content": (
        f"Here is the current dashboard plan:\n{current}\n\n"
        f"Change it as follows and return the full updated plan. Keep widgets the user "
        f"didn't ask to change.\n\n{_request(instruction)}"
    )}]
    spec, content = _ask(messages)
    return spec, messages + [{"role": "assistant", "content": content}]


def repair(history: list, failures: list[dict]) -> dict:
    """Second pass: show Claude the queries that failed and get a corrected full plan."""
    lines = "\n".join(f"- widget {f['title']!r}: {f['error']}" for f in failures)
    messages = history + [{"role": "user", "content": (
        f"These widgets failed when their SQL ran on ClickHouse:\n{lines}\n\n"
        "Return the full plan again with those queries fixed (or the widgets replaced). "
        "Keep the widgets that worked unchanged."
    )}]
    spec, _ = _ask(messages)
    return spec
