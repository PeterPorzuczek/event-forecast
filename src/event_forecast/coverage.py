"""Explicit coverage declarations and local calendar dates."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
import json
import re
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .errors import ValidationError


def as_date(value: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValidationError("Dates must use YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError("Invalid calendar date") from exc


def date_range(start: str, end: str) -> tuple[str, ...]:
    first, last = as_date(start), as_date(end)
    return tuple((first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1))


@dataclass(frozen=True)
class CoverageSpec:
    """Declare a timezone, ordered (area, category) groups and complete calendar dates.

    Naive event timestamps are interpreted as local wall time. Aware timestamps
    are converted to ``timezone`` before assigning a date. Completeness is never
    inferred from events. Inputs are normalized to immutable tuples.
    """

    timezone: str
    groups: tuple[tuple[str, str], ...]
    start: str
    end: str
    complete_dates: tuple[str, ...]

    def __post_init__(self) -> None:
        try:
            ZoneInfo(self.timezone)
            groups = tuple(tuple(g) for g in self.groups)
            complete = tuple(sorted(set(self.complete_dates)))
        except (TypeError, ValueError, ZoneInfoNotFoundError) as exc:
            raise ValidationError("Invalid timezone, groups or complete_dates") from exc
        calendar = date_range(self.start, self.end)
        if not calendar or not groups:
            raise ValidationError("A nonempty date range and explicit groups are required")
        if any(len(g) != 2 or any(not isinstance(v, str) or not v.strip() for v in g) for g in groups):
            raise ValidationError("Each group must contain two nonempty string labels")
        if len(set(groups)) != len(groups):
            raise ValidationError("Groups must be unique")
        if not set(complete) <= set(calendar):
            raise ValidationError("Complete dates must be inside the declared range")
        object.__setattr__(self, "groups", groups)
        object.__setattr__(self, "complete_dates", complete)

    def to_json(self) -> str:
        """Return canonical JSON without writing a file."""
        return json.dumps(
            dict(
                timezone=self.timezone,
                groups=self.groups,
                start=self.start,
                end=self.end,
                complete_dates=self.complete_dates,
            ),
            indent=2,
            sort_keys=True,
        )

    @classmethod
    def from_json(cls, value: str | Mapping[str, Any]) -> CoverageSpec:
        """Read JSON text or a mapping, also accepting archived start_date/end_date.

        Export metadata and experiment settings are not coverage and are ignored.
        Conflicting canonical and archived date keys are rejected.
        """
        try:
            data = json.loads(value) if isinstance(value, str) else dict(value)
            for key in ("start", "end"):
                if key in data and key + "_date" in data and data[key] != data[key + "_date"]:
                    raise ValidationError("Conflicting coverage date fields")
            return cls(
                timezone=data["timezone"],
                groups=data["groups"],
                start=data.get("start", data.get("start_date")),
                end=data.get("end", data.get("end_date")),
                complete_dates=data["complete_dates"],
            )
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValidationError("Coverage requires timezone, groups, start, end and complete_dates") from exc
