"""Chat tools of the Orchestrator (SPEC 8.2, task 04 section 4).

Eight data tools + `search_gallup_docs` + `request_handoff`. All are code; only `sql_sandbox` needs the model to
write SQL. Every tool reads only the session team: the team id is injected here and a model-supplied `team_id` (or any
unknown argument) is dropped. Results contain only the fields the model needs. Every number returned is recorded in
`ChatTools.values` so the chat output check (guard/chat_output.py) can compare the answer with it.

Data: `agent.db` (read-only). Column names differ between the pipeline's agent.db (data handbook 8: `change`,
`is_decline`, `card_role`, `business_kpis`, `cycle_no`, `is_assigned`) and the older app build (`change_vs_prev`,
`picked_this_cycle`, `kpis`, `cycle`, `assigned`); `AgentData` maps both to one set of names, and
`AgentData.missing()` reports anything it cannot map (run it once at start-up).
"""

from __future__ import annotations

import ast
import json
import re
import operator
import sqlite3
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Callable

import config
from tools.stats import kpi_change

ITEMS = [f"Q{i:02d}" for i in range(1, 13)]
LEVEL_IDS = {"basic": "Basic Needs", "individual": "Individual Contribution", "teamwork": "Teamwork", "growth": "Growth"}
LEVEL_OF = {**{i: "basic" for i in ("Q01", "Q02")}, **{i: "individual" for i in ("Q03", "Q04", "Q05", "Q06")},
            **{i: "teamwork" for i in ("Q07", "Q08", "Q09", "Q10")}, **{i: "growth" for i in ("Q11", "Q12")}}

# canonical name -> candidate column names, per logical table
TABLES = {"items": ["item_scores"], "levels": ["level_scores"], "overall": ["overall"],
          "kpis": ["business_kpis", "kpis"], "commitments": ["commitments"], "history": ["history"]}
COLUMNS = {
    "items": {"team": ["team_id"], "year": ["year"], "item_id": ["item_id", "item"], "level": ["level"],
              "short_name": ["short_name"], "mean": ["mean"], "change": ["change", "change_vs_prev"],
              "is_decline": ["is_decline", "decline"], "percentile": ["percentile"],
              "answers": ["answers", "respondents", "n"], "mean_rank": ["mean_rank", "r_mean"],
              "percentile_rank": ["percentile_rank", "r_pct"], "combined_rank": ["combined_rank", "combined"],
              "card_role": ["card_role", "picked_this_cycle"]},
    "levels": {"team": ["team_id"], "year": ["year"], "level": ["level"], "mean": ["mean"],
               "change": ["change", "change_vs_prev"]},
    "overall": {"team": ["team_id"], "year": ["year"], "mean": ["grand_mean", "overall_mean", "mean"],
                "change": ["change", "change_vs_prev"], "percentile": ["percentile", "overall_percentile"],
                "respondents": ["respondents"], "response_rate": ["response_rate"]},
    "kpis": {"team": ["team_id"], "year": ["year"], "kpi": ["kpi_name", "metric", "kpi"], "value": ["value"],
             "unit": ["unit"], "change": ["change"], "direction": ["direction"]},
    "commitments": {"team": ["team_id"], "cycle": ["cycle_no", "cycle"], "item_id": ["item_id"],
                    "action_text": ["action_text", "text"], "status": ["status"], "due_date": ["due_date"],
                    "is_assigned": ["is_assigned", "assigned"]},
    "history": {"team": ["team_id"]},  # every other history column is passed through as is
}
OPTIONAL = {"items": {"is_decline", "change", "short_name", "answers"}, "levels": {"change"},
            "overall": {"change", "respondents", "response_rate"}, "kpis": {"unit", "change", "direction"},
            "commitments": set(), "history": set()}

# field -> display kind used by the chat output check (SPEC 9.4)
FIELD_KIND = {"mean": "2dp", "change": "2dp", "percentile": "int", "answers": "int", "respondents": "int",
              "mean_rank": "rank", "percentile_rank": "rank", "combined_rank": "rank", "response_rate": "rate",
              "value": "kpi", "result": "calc"}

# #87: the tables the SQL sandbox holds, so the model does not guess names. No team column is named (AGENTS rule 4):
# each table holds only this team's rows. tests/test_chat_tools_sql.py checks this against build_agent_db.
SQL_TABLES = {
    "item_scores": "year, item_id, level, short_name, mean, change_vs_prev, percentile, respondents, mean_rank, "
                   "percentile_rank, combined_rank, picked_this_cycle",
    "level_scores": "year, level, mean",
    "overall": "year, overall_mean, overall_percentile, respondents, response_rate",
    "kpis": "year, metric, value, direction",
    "commitments": "cycle, item_id, action_text, status, due_date, assigned",
    "history": "cycle, item_id, decision_summary, date, follow_up_label",
}
SQL_TABLE_TEXT = "; ".join(f"{t}({c})" for t, c in SQL_TABLES.items())

# words that name one handout in a manager's question (a document filter is kept only then; Q10)
DOC_WORDS = {"d01": r"hierarch|elements of engagement", "d02": r"interpret", "d03": r"outline|agenda|steps?",
             "d04": r"five signs|signs of an effective|effective (?:team )?conversation"}

HANDOFF = {  # SPEC 8.2 request_handoff targets -> page of the "Go to" button. core/chat_service.py runs the agent.
    "coach.adjust_kit": "Plan the meeting",
    "plan.assistant_unstick": "Track actions",
    "plan.assistant_prep_review": "Review and decide",
    "plan.assistant_update": "Track actions",
}
# Places on a page the "Go to" button can jump to (user request 2026-11-17): name -> (page, anchor id on that page)
SCORE_FIELDS = {"mean", "percentile", "overall_mean", "overall_percentile"}
PLACES = {
    "Business goal": ("Read the results", "part-goal"),
    "Three items": ("Read the results", "part-items"),
    "Still open from last cycle": ("Read the results", "part-still-open"),
    "Commitment statuses": ("Track actions", "part-statuses"),
    "Reminders": ("Track actions", "part-reminders"),
    "First review date": ("Record what was agreed", "part-first-review"),  # #105
    "Review date": ("Track actions", "part-review-date"),  # the date chip that moves the review
    "Review statuses": ("Review and decide", "part-statuses"),
    "Team's answers": ("Review and decide", "part-answers"),
    "Evidence": ("Review and decide", "part-evidence"),
    "Review summary": ("Review and decide", "part-summary"),
}
PAGES = ["Dashboard", "Survey overview", "Score record", "Decision History", "Read the results", "Plan the meeting",
         "Record what was agreed", "Track actions", "Review and decide"]


def dec(v: Any) -> Decimal | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        return Decimal(str(v))
    except InvalidOperation:
        return None


def plain(v: Any) -> Any:
    """JSON-safe value for the model: Decimals as strings, unrounded (rounding is a display rule)."""
    if isinstance(v, Decimal):
        return format(v.normalize(), "f") if v == v.to_integral() else str(v)
    if isinstance(v, float):
        return plain(Decimal(str(v)))
    return v


# ---------------------------------------------------------------- data access
class AgentData:
    """Read-only, single-team access to agent.db with column mapping."""

    def __init__(self, path: str | Path, team_id: str):
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        self.con = sqlite3.connect(uri, uri=True)
        self.con.row_factory = sqlite3.Row
        self.team_id = team_id
        self.tables: dict[str, str] = {}
        self.cols: dict[str, dict[str, str]] = {}
        present = {r[0] for r in self.con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for logical, names in TABLES.items():
            table = next((n for n in names if n in present), None)
            if not table:
                continue
            self.tables[logical] = table
            actual = [r[1] for r in self.con.execute(f'PRAGMA table_info("{table}")')]
            mapping = {}
            for canon, cands in COLUMNS[logical].items():
                col = next((c for c in cands if c in actual), None)
                if col:
                    mapping[canon] = col
            if logical == "history":
                mapping.update({c: c for c in actual if c != mapping.get("team")})
            if "team" not in mapping:  # fail closed: a table we cannot scope to one team is treated as absent
                del self.tables[logical]
                continue
            self.cols[logical] = mapping

    def missing(self) -> list[str]:
        out = [f"table {t} (or its team column)" for t in TABLES if t not in self.tables]
        for logical, mapping in self.cols.items():
            out += [f"{logical}.{c}" for c in COLUMNS[logical] if c not in mapping and c not in OPTIONAL[logical]]
        return out

    def column_names(self) -> set[str]:
        return {c for m in self.cols.values() for c in m.values()} | set(self.tables.values())

    def rows(self, logical: str, where: str = "", params: tuple = ()) -> list[dict]:
        if logical not in self.tables:
            return []
        m = self.cols[logical]
        select = ", ".join(f'"{col}" AS "{canon}"' for canon, col in m.items() if canon != "team")
        sql = f'SELECT {select} FROM "{self.tables[logical]}"'
        conds, args = [], []
        if "team" in m:
            conds.append(f'"{m["team"]}" = ?')
            args.append(self.team_id)
        if where:
            conds.append(where)
            args += list(params)
        if conds:
            sql += " WHERE " + " AND ".join(conds)
        return [dict(r) for r in self.con.execute(sql, args)]

    def latest_year(self, max_year: int | None = None) -> int | None:
        """Latest survey year in agent.db, not after `max_year` (the year of the demo date or the cycle's survey)."""
        years = [r["year"] for r in self.rows("items") if r.get("year") is not None
                 and (max_year is None or r["year"] <= max_year)]
        return max(years) if years else None


# ---------------------------------------------------------------- tools
@dataclass
class Recorded:
    field: str
    value: Decimal
    item: str | None = None  # the item the number belongs to, for the chat check (#101)
    name: str | None = None
    year: Any = None  # the survey year, so calculate never adds one year to another (#105)


REVIEW_PLACES = ("First review date", "Review date")


@dataclass
class ChatTools:
    data: AgentData
    step: int | None = None  # the cycle's step: the review date is set on step 5, and moved on Track actions after it
    latest_year: int | None = None
    max_year: int | None = None  # do not answer from a survey after this year (demo date)
    search: Callable[..., list[dict]] | None = None  # rag.retriever-compatible: (query, item_id, level, doc, k)
    sql: Callable[[str], dict] | None = None  # returns {"rows": [...]} or {"error": "..."} (+ "raw" for check_answer)
    rag_k: int = 3  # RAG_K_CHAT, per message in total
    max_rows: int = 100  # SQL_MAX_ROWS
    handoff_available: bool = True  # SPEC 15.3: core/chat_service.run_handoff runs the target after the answer
    handoff: dict | None = None  # {"target", "instruction"} the Orchestrator asked for
    values: list[Recorded] = field(default_factory=list)
    chunks: dict[str, dict] = field(default_factory=dict)
    sources: list[dict] = field(default_factory=list)
    sql_log: list[dict] = field(default_factory=list)
    last_table: list[dict] | None = None  # set only when the model asks for a table (show_table)
    sql_results: list[Any] = field(default_factory=list)  # raw sandbox results, for check_answer
    button: dict | None = None
    manager_message: str = ""  # this message, names replaced: search filters must come from it (Q10)

    def __post_init__(self) -> None:
        if self.latest_year is None:
            self.latest_year = self.data.latest_year(self.max_year)

    # ---- definitions sent to the model (no team id anywhere)
    @staticmethod
    def specs() -> list[dict]:
        def fn(name: str, description: str, props: dict, required: list[str] | None = None) -> dict:
            return {"type": "function", "name": name, "description": description,
                    "parameters": {"type": "object", "properties": props, "required": required or [],
                                   "additionalProperties": False}}
        item = {"type": "string", "enum": ["Q00", *ITEMS]}
        show = {"type": "boolean", "description": "true to show the result as a small table under the answer."}
        year = {"type": "integer", "description": "Survey year; omit for the latest survey."}
        level = {"type": "string", "enum": list(LEVEL_IDS)}
        return [
            fn("get_item", "One item of this team: mean, change, Decline Indicator, percentile, answers, mean rank, "
               "percentile rank, combined rank and card_role for a survey year, or for every year (all_years).",
               {"item_id": item, "year": year, "all_years": {"type": "boolean"}, "show_table": show}, ["item_id"]),
            fn("list_items", "Items of this team for a year, sorted. Omit level to get all 12 items in one call.",
               {"year": year, "level": level, "sort_by": {"type": "string", "enum": ["change", "percentile", "mean"]},
                "order": {"type": "string", "enum": ["asc", "desc"]}, "limit": {"type": "integer", "minimum": 1,
                                                                                 "maximum": 12}, "show_table": show}),
            fn("compare", "Two values side by side: two items, one item in two years, or an item against its level "
               "mean. Returns both values only; use calculate for the difference.",
               {"item_id": item, "other_item_id": item, "year": year, "other_year": year,
                "against_level": {"type": "boolean"}}, ["item_id"]),
            fn("get_levels_overall", "The four level scores, overall mean and percentile, respondents and response "
               "rate for a year.", {"year": year}),
            fn("get_kpis", "This team's business KPIs by year with direction (only KPIs the team has).",
               {"metric": {"type": "string"}, "show_table": show}),
            fn("get_commitments_history", "This cycle's confirmed commitments with status and whether an owner is "
               "assigned (never a name), plus Decision History.",
               {"item_id": item, "status": {"type": "string", "enum": ["not_started", "in_progress", "done"]}}),
            fn("calculate", "Arithmetic on numbers taken from earlier tool results (difference, ratio, average). "
               "Use + - * / and parentheses only.", {"expression": {"type": "string"}}, ["expression"]),
            fn("sql_sandbox", "One read-only SELECT over this team's tables when no other tool can answer. "
               "At most 100 rows. Never AVG or SUM over means or percentiles. The only tables: " + SQL_TABLE_TEXT
               + ". Response rate and respondents by year are in overall (or use get_levels_overall).",
               {"sql": {"type": "string"},
                                                                                  "show_table": show}, ["sql"]),
            fn("search_gallup_docs", "Passages from the Gallup handouts (at most 3 per message in total).",
               {"query": {"type": "string"}, "item_id": item, "level": level,
                "doc": {"type": "string", "enum": ["d01", "d02", "d03", "d04"]}}, ["query"]),
            fn("request_handoff", "Ask the app to hand work to another agent or to show a 'Go to' button for a page.",
               {"target": {"type": "string", "enum": [*HANDOFF, "go_to"]},
                "instruction": {"type": "string", "description": "For go_to: the page name. Otherwise: what the manager asked for."},
                "place": {"type": "string", "enum": list(PLACES), "description": "For go_to: the part of the page to jump to, if one fits."}},
               ["target"]),
        ]

    # ---- execution
    def run(self, name: str, arguments: dict[str, Any]) -> dict:
        spec = next((s for s in self.specs() if s["name"] == name), None)
        if spec is None:
            return {"error": f"unknown tool {name}"}
        allowed = set(spec["parameters"]["properties"])
        args = {k: v for k, v in (arguments or {}).items() if k in allowed}  # drops team_id and anything else
        show = bool(args.pop("show_table", False))
        try:
            result = getattr(self, f"_t_{name}")(**args)
        except (TypeError, ValueError) as e:
            return {"error": f"invalid arguments: {e}"}
        except Exception:  # never crash the chat (SPEC 10); the caller logs the tool call
            return {"error": "tool failed"}
        if show and "error" not in result:
            rows = result.get("items") or result.get("kpis") or result.get("rows") or result.get("years")
            if rows:
                self.last_table = display_table(rows)
            else:  # Q22, 2026-11-30: "the table below" with no table
                result["table"] = "There are no rows, so no table is shown. Do not mention a table."
        return result

    def _record(self, row: dict, fields: tuple[str, ...]) -> dict:
        out = {}
        for k, v in row.items():
            if k in fields and (d := dec(v)) is not None:
                self.values.append(Recorded(k, d, row.get("item_id"), row.get("short_name"), row.get("year")))
            out[k] = plain(v)
        if (d := dec(row.get("response_rate"))) is not None:  # #89: the model copies what it gets; give it "80.9%"
            out["response_rate"] = display_rate(d)
        return out

    def _source(self, page: str, year: Any = None) -> None:
        s = {"kind": "data", "page": page, "year": year}
        if s not in self.sources:
            self.sources.append(s)

    def _year(self, year: Any) -> int | None:
        return int(year) if year is not None else self.latest_year

    _ITEM_NUM = ("mean", "change", "percentile", "answers", "mean_rank", "percentile_rank", "combined_rank")

    def _item_row(self, r: dict) -> dict:
        if "is_decline" in r:
            r["is_decline"] = None if r["is_decline"] is None else bool(r["is_decline"])
        return self._record(r, self._ITEM_NUM)

    def _t_get_item(self, item_id: str, year: int | None = None, all_years: bool = False) -> dict:
        if all_years:
            rows = [r for r in self.data.rows("items", '"{}" = ?'.format(self.data.cols["items"]["item_id"]),
                                              (item_id,))
                    if self.max_year is None or (r.get("year") or 0) <= self.max_year]
            rows.sort(key=lambda r: r.get("year") or 0)
            for r in rows:
                self._source("Score record", r.get("year"))
            return {"item_id": item_id, "years": [self._item_row(r) for r in rows]}
        y = self._year(year)
        rows = self.data.rows("items", '"{}" = ? AND "{}" = ?'.format(self.data.cols["items"]["item_id"],
                                                                     self.data.cols["items"]["year"]), (item_id, y))
        if not rows:
            return {"available": False, "item_id": item_id, "year": y,
                    "reason": "No result for this item and year (not surveyed, or hidden because fewer than 4 "
                              "people responded)."}  # MIN_N on respondents: spec/OPEN_ITEMS.md #30
        self._source("Score record", y)
        return {"available": True, **self._item_row(rows[0])}

    def _t_list_items(self, year: int | None = None, level: str | None = None, sort_by: str = "mean",
                      order: str = "asc", limit: int = 12) -> dict:
        y = self._year(year)
        note = None
        if level and self.manager_message and not any(
                w in self.manager_message.lower() for w in (level.lower(), LEVEL_IDS.get(level, "").lower()) if w):
            # chat eval Q5: "Which items dropped the most?" was asked level by level, four calls; the question names
            # no level, so the first call answers for all 12 items
            level, note = None, "All 12 items are here; no need to call again for other levels."
        rows = [r for r in self.data.rows("items", '"{}" = ?'.format(self.data.cols["items"]["year"]), (y,))
                if r.get("item_id") in ITEMS and (level is None or LEVEL_OF.get(r["item_id"]) == level)]
        key = sort_by if sort_by in ("change", "percentile", "mean") else "mean"
        present = [r for r in rows if r.get(key) is not None]
        present.sort(key=lambda r: (Decimal(str(r[key])), r["item_id"]), reverse=(order == "desc"))
        result = [self._item_row(r) for r in present[: max(1, min(int(limit), 12))]]
        if result:
            self._source("Score record", y)
        out = {"year": y, "items": result, "without_value": [r["item_id"] for r in rows if r.get(key) is None]}
        return {**out, "note": note} if note else out

    def _t_compare(self, item_id: str, other_item_id: str | None = None, year: int | None = None,
                   other_year: int | None = None, against_level: bool = False) -> dict:
        a = self._t_get_item(item_id, year)
        if against_level:
            lv = LEVEL_OF.get(item_id)
            y = self._year(year)
            rows = [r for r in self.data.rows("levels", '"{}" = ?'.format(self.data.cols["levels"]["year"]), (y,))
                    if r.get("level") in (lv, LEVEL_IDS.get(lv))]
            b = {"level": lv, "year": y, **(self._record(rows[0], ("mean", "change")) if rows else {"available": False})}
        else:
            b = self._t_get_item(other_item_id or item_id, other_year if other_year is not None else year)
        return {"a": a, "b": b, "note": "Use calculate for any difference."}

    def _t_get_levels_overall(self, year: int | None = None) -> dict:
        y = self._year(year)
        levels = [self._record(r, ("mean", "change"))
                  for r in self.data.rows("levels", '"{}" = ?'.format(self.data.cols["levels"]["year"]), (y,))]
        overall = self.data.rows("overall", '"{}" = ?'.format(self.data.cols["overall"]["year"]), (y,))
        if not levels and not overall:
            return {"available": False, "year": y, "reason": "No reportable result for this year."}
        self._source("Survey overview", y)
        out = self._record(overall[0], ("mean", "change", "percentile", "respondents", "response_rate")) if overall else None
        if out is not None and out.get("change") is None:  # chat eval Q6: the change vs the previous survey, by code
            ycol = self.data.cols["overall"]["year"]
            prev = self.data.rows("overall", f'"{ycol}" < ? ORDER BY "{ycol}" DESC LIMIT 1', (y,))
            now, before = dec(overall[0].get("mean")), dec(prev[0].get("mean")) if prev else None
            if now is not None and before is not None:  # SPEC 4.2: None when the previous survey is not reportable
                diff = now - before
                self.values.append(Recorded("change", diff))
                shown = round_display(diff, 2)
                out["change"] = ("+" if shown > 0 else "") + format(shown, "f")
                out["change_from_year"] = prev[0].get("year")
        return {"year": y, "levels": levels, "overall": out}

    def _t_get_kpis(self, metric: str | None = None) -> dict:
        rows = self.data.rows("kpis")
        if metric:  # #79: "customer experience score" matches customer_experience_score and its label
            rows = [r for r in rows if metric_matches(metric, str(r.get("kpi", "")))]
        rows.sort(key=lambda r: (str(r.get("kpi")), r.get("year") or 0))
        out = []
        for i, r in enumerate(rows):
            for k in ("value", "change"):
                if (d := dec(r.get(k))) is not None:
                    self.values.append(Recorded(f"kpi_{k}", d))
            row = plain_row(r)
            metric_id = str(r.get("kpi", ""))
            if metric_id in config.KPIS:  # the label and the value as the app shows them
                row["kpi"] = config.KPIS[metric_id][0]
                if (d := dec(r.get("value"))) is not None:
                    row["value"] = display_kpi(metric_id, d)
                    before = rows[i - 1] if i else {}
                    p = dec(before.get("value"))
                    if r.get("change") is None and p is not None and before.get("kpi") == r.get("kpi") \
                            and before.get("year") == (r.get("year") or 0) - 1:  # by code, so the model never subtracts
                        self.values.append(Recorded("kpi_change", d - p))
                        row["change"] = kpi_change(metric_id, d, p)["change"]
            out.append(row)
        if out:
            self._source("Score record", None)
        return {"kpis": out} if out else {"kpis": [], "reason": "This team has no data for this metric."}

    def _t_get_commitments_history(self, item_id: str | None = None, status: str | None = None) -> dict:
        commitments = self.data.rows("commitments")
        if commitments:
            current = max((c.get("cycle") or 0) for c in commitments)
            commitments = [c for c in commitments if (c.get("cycle") or 0) == current]
        commitments = [{**c, "is_assigned": None if c.get("is_assigned") is None else
                        str(c["is_assigned"]).lower() in ("1", "yes", "true")}
                       for c in commitments if (not item_id or c.get("item_id") == item_id)
                       and (not status or c.get("status") == status)]
        history = [h for h in self.data.rows("history") if not item_id or h.get("item_id") in (item_id, None)]
        for h in history:
            self.sources.append({"kind": "history", "date": h.get("decision_month") or h.get("date"),
                                 "cycle": h.get("cycle_no", h.get("cycle"))})
        return {"commitments": [plain_row(c) for c in commitments], "history": [plain_row(h) for h in history]}

    def _mixes_years(self, expression: str) -> bool:
        """True when the expression adds up means or percentiles that no single survey year holds (#102, #105).
        Whole numbers are left out: a 3 may be a count ("/ 3")."""
        code = expression.replace("−", "-")
        if not re.search(r"\+|-\s*\(?\s*-", code):
            return False
        years = []
        for text in re.findall(r"\d+\.\d+|\d{2,}", code):
            n = Decimal(text)
            hit = {v.year for v in self.values if v.year is not None and v.field in SCORE_FIELDS
                   and n in (v.value, round_display(v.value, 2), round_display(v.value, 1), round_display(v.value, 0))}
            if hit:
                years.append(hit)
        return len(years) > 1 and not set.intersection(*years)

    def _t_calculate(self, expression: str) -> dict:
        known = {v.value.normalize() for v in self.values}
        known |= {q for v in self.values for q in (round_display(v.value, 2), round_display(v.value, 1),
                                                   round_display(v.value, 0))}
        if self._mixes_years(expression):
            return {"error": "adding or averaging means or percentiles of different years is not a valid statistic; "
                             "give each year's value instead"}
        try:
            result = safe_eval(expression, lambda d: d.normalize() in known or (d == d.to_integral() and
                                                                                  0 < d <= 12) or d == 100)
            result = result.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP).normalize()
        except ValueError as e:
            return {"error": str(e)}
        except ArithmeticError:
            return {"error": "the result is out of range"}
        self.values.append(Recorded("result", result))
        shown = round_display(result, 2)  # the model copies this: 0.868 is written 0.87 (SPEC 9.4)
        return {"expression": expression, "result": plain(result)} if result == shown else \
            {"expression": expression, "result": format(shown, "f"), "exact": plain(result)}

    def _t_sql_sandbox(self, sql: str) -> dict:
        if self.sql is None:
            return {"error": "sandbox unavailable"}
        out = self.sql(sql) or {}
        if "raw" in out:
            self.sql_results.append(out["raw"])
        rows = list(out.get("rows") or [])[: self.max_rows]
        self.sql_log.append({"sql": sql, "rows": len(rows), "error": out.get("error")})
        if out.get("error"):
            return {"error": str(out["error"]), "hint": "You may fix the SQL once. The only tables: " + SQL_TABLE_TEXT}
        recorded = []
        for r in rows:
            for k, v in dict(r).items():
                if (d := dec(v)) is not None and not isinstance(v, str):
                    item = dict(r).get("item_id")
                    self.values.append(Recorded(k if k in FIELD_KIND else "sql", d, item if item in ITEMS else None,
                                                None, dict(r).get("year")))
            row = plain_row(dict(r))
            if (d := dec(row.get("response_rate"))) is not None:  # "80.9%", as in get_levels_overall
                row["response_rate"] = display_rate(d)
            recorded.append(row)
        self._source("Score record", None)
        return {"rows": recorded, "row_count": len(recorded)}

    def _t_search_gallup_docs(self, query: str, item_id: str | None = None, level: str | None = None,
                              doc: str | None = None) -> dict:
        left = self.rag_k - len(self.chunks)
        if left <= 0 or self.search is None:
            return {"passages": [], "note": "No more passages for this message." if left <= 0 else "Retrieval off."}
        item_id, level, doc, ignored = self._asked_filters(item_id, level, doc)
        found = self.search(query=query, item_id=item_id, level=LEVEL_IDS.get(level, level) if level else None,
                            doc=doc, k=left) or []
        passages = []
        for c in found[:left]:
            p = {k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section", "text")}
            if p["chunk_id"] and p["text"] and p["chunk_id"] not in self.chunks:
                self.chunks[p["chunk_id"]] = p
                passages.append(p)
                self.sources.append({"kind": "gallup", "doc": p["doc"], "title": p["title"],
                                     "page": p["page_or_section"], "chunk_id": p["chunk_id"],
                                     "excerpt": excerpt(p["text"])})
        out = {"passages": passages} if passages else {"passages": [], "note": "The Gallup materials do not cover this."}
        if ignored:
            out["ignored_filters"] = ignored  # the manager did not ask about these
        return out

    def _asked_filters(self, item_id, level, doc):
        """Q10 (evaluation 2026-11-15, 3 of 4 runs): the model narrowed a general question with an item, a level and
        a handout nobody asked about ("Q07", "teamwork", "d02") and got the wrong passages. A filter is kept only
        when the manager's message names it."""
        text = self.manager_message.lower()
        if not text:
            return item_id, level, doc, []
        ignored = []
        if item_id and not re.search(rf"\bq0?{int(item_id[1:])}\b", text) and not any(
                r.get("short_name") and str(r["short_name"]).lower() in text
                for r in self.data.rows("items") if r.get("item_id") == item_id):
            ignored.append(f"item {item_id}")
            item_id = None
        if level and not any(w in text for w in (level.lower(), LEVEL_IDS.get(level, "").lower()) if w):
            ignored.append(f"level {level}")
            level = None
        if doc and not re.search(DOC_WORDS.get(doc, r"(?!)"), text):
            ignored.append(f"document {doc}")
            doc = None
        return item_id, level, doc, ignored

    def _t_request_handoff(self, target: str, instruction: str | None = None, place: str | None = None) -> dict:
        if place in REVIEW_PLACES and self.step is not None:  # code knows where the date is set now (#105)
            place = "Review date" if self.step >= 4 else "First review date"
        if target == "go_to" and place in PLACES:
            page, anchor = PLACES[place]
            self.button = {"label": f"Go to {place}", "page": page, "anchor": anchor}
            return {"available": True, "page": page, "place": place}
        if target == "go_to":
            page = next((p for p in PAGES if instruction and p.lower() == instruction.strip().lower()), None)
            if not page:
                return {"error": f"unknown page; use one of {PAGES}"}
            self.button = {"label": f"Go to {page}", "page": page}
            return {"available": True, "page": page}
        if target not in HANDOFF:
            return {"error": "unknown target"}
        self.button = {"label": f"Go to {HANDOFF[target]}", "page": HANDOFF[target]}
        if self.handoff_available:
            self.handoff = {"target": target, "instruction": (instruction or "").strip()}
        return {"available": self.handoff_available, "page": HANDOFF[target]}


def _words(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def metric_matches(query: str, metric_id: str) -> bool:
    """A KPI asked for by id, label or words: "customer experience" -> customer_experience_score."""
    q = _words(query)
    names = [_words(metric_id), _words(config.KPIS.get(metric_id, ("",))[0])]
    return bool(q) and any(q in n or set(q.split()) <= set(n.split()) for n in names)


def display_rate(value: Decimal) -> str:
    """A response rate as shown: a fraction becomes a percentage with 1 decimal."""
    pct = value * 100 if value <= 1 else value
    return format(round_display(pct, 1), "f") + "%"


def display_kpi(metric_id: str, value: Decimal) -> str:
    """A KPI value in its display format (config.KPIS): pct1 = x100, 1 decimal, %; dec1; dec2."""
    kind = config.KPIS[metric_id][2]
    if kind == "pct1":
        return format(round_display(value * 100, 1), "f") + "%"
    return format(round_display(value, 2 if kind == "dec2" else 1), "f")


def plain_row(row: dict) -> dict:
    return {k: plain(v) for k, v in row.items()}


def round_display(value: Decimal, places: int) -> Decimal:
    q = Decimal(1).scaleb(-places)
    return value.quantize(q, rounding=ROUND_HALF_UP)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def safe_eval(expression: str, literal_ok: Callable[[Decimal], bool]) -> Decimal:
    """+ - * / and parentheses over Decimal literals; each literal must pass `literal_ok`."""
    try:
        tree = ast.parse(expression.replace("−", "-"), mode="eval")
    except SyntaxError:
        raise ValueError("not an arithmetic expression") from None

    def ev(node: ast.AST) -> Decimal:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            d = Decimal(str(node.value))
            if not literal_ok(d):
                raise ValueError(f"{node.value} is not a value from an earlier tool result")
            return d
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            right = ev(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ValueError("division by zero")
            return _OPS[type(node.op)](ev(node.left), right)
        raise ValueError("only numbers, + - * / and parentheses are allowed")

    return ev(tree)


def sql_tool_adapter(agent_db: str | Path, team_id: str, as_of_date: str, sql_tool_path: str | Path) -> Callable[[str], dict]:
    """Wrap the pipeline's 5_app_integration/sql_tool.py `answer_query` (data handbook 9). It is loaded by file path
    because the folder name starts with a digit. The result is normalised to {"rows": [...]} / {"error": ...}."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("sql_tool", str(sql_tool_path))
    if spec is None or spec.loader is None:
        raise ImportError(sql_tool_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def run(sql: str) -> dict:
        try:
            out = module.answer_query(str(agent_db), team_id, sql, as_of_date)
        except Exception as e:  # the sandbox reports refusals as errors
            return {"error": str(e)}
        if isinstance(out, dict):
            if out.get("error"):
                return {"error": out["error"]}
            rows = out.get("rows", [])
            cols = out.get("columns")
            if cols and rows and not isinstance(rows[0], dict):
                rows = [dict(zip(cols, r)) for r in rows]
            return {"rows": rows, "raw": out}
        if isinstance(out, list):
            return {"rows": out, "raw": out}
        return {"error": "unexpected sandbox result"}

    run.check_answer = getattr(module, "check_answer", None)  # type: ignore[attr-defined]
    return run


def dumps(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False, default=str)


LABELS = {"year": "Year", "item_id": "Item", "short_name": "Short name", "level": "Level", "mean": "Mean",
          "change": "Change", "is_decline": "Decline Indicator", "percentile": "Percentile", "answers": "Answers",
          "mean_rank": "Mean rank", "percentile_rank": "Percentile rank", "combined_rank": "Combined rank",
          "card_role": "Role", "kpi": "KPI", "value": "Value", "unit": "Unit", "direction": "Direction",
          "grand_mean": "Overall mean", "respondents": "Respondents", "response_rate": "Response rate"}


def display_table(rows: list[dict]) -> list[dict]:
    """A table for the chat: labelled columns, values at display rounding (SPEC 9.4 / handbook 6.3); no internal
    column names. Unknown columns are labelled from their name and shown as given."""
    out = []
    for r in rows[:12]:
        row = {}
        for k, v in r.items():
            label = LABELS.get(k, k.replace("_", " ").capitalize())
            d = dec(v) if k in NUMERIC_FIELDS else None
            if d is None:
                row[label] = v
            elif k in ("mean", "grand_mean"):
                row[label] = format(round_display(d, 2), "f")
            elif k == "change":
                q = round_display(d, 2)
                row[label] = ("+" if q > 0 else "") + format(q, "f").replace("-", "−")
            elif k in ("percentile", "answers", "respondents"):
                row[label] = format(round_display(d, 0), "f")
            elif k == "response_rate":
                row[label] = format(round_display(d * 100 if d <= 1 else d, 0), "f") + "%"
            else:  # ranks and KPI values as stored (rank text / the KPI's own format is applied by the UI helper)
                row[label] = plain(d)
        out.append(row)
    return out


NUMERIC_FIELDS = {"mean", "grand_mean", "change", "percentile", "answers", "respondents", "response_rate",
                  "mean_rank", "percentile_rank", "combined_rank", "value"}


def excerpt(text: str, sentences: int = 2) -> str:
    """SPEC 6.2: an expanded Gallup source shows one or two sentences only (copyright)."""
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return " ".join(parts[:sentences])
