"""fill_placeholders (SPEC 9.3): statistical numbers reach the screen only through here."""

from __future__ import annotations

import re

from core.results import TeamResults
from guard.output import PLACEHOLDER
from tools.stats import change, fmt_change, fmt_mean, fmt_percentile


def placeholder_values(results: TeamResults, extra: dict[str, str] | None = None) -> dict[str, str]:
    values: dict[str, str] = dict(extra or {})
    if results.hidden:
        return values
    for key, s in [*results.items.items(), ("OVERALL", results.overall)]:
        values[f"{key}.mean"] = fmt_mean(s.mean)
        values[f"{key}.prev_mean"] = fmt_mean(s.prev_mean)
        values[f"{key}.change"] = fmt_change(change(s.mean, s.prev_mean))
        values[f"{key}.percentile"] = fmt_percentile(s.percentile)
    for level in results.levels:
        values[f"{level.level}.mean"] = fmt_mean(level.mean)
        values[f"{level.level}.prev_mean"] = fmt_mean(level.prev_mean)
        values[f"{level.level}.change"] = fmt_change(level.change)
    return values


def fill_placeholders(text: str, values: dict[str, str]) -> str:
    return PLACEHOLDER.sub(lambda m: values.get(f"{m.group(1)}.{m.group(2)}", "—"), text)
