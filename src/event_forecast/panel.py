"""Prepare neutral daily panels without imputing unknown labels."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from .coverage import CoverageSpec, as_date, date_range
from .errors import ValidationError

GROUP = ["area", "category"]


def prepare_daily_panel(events: Iterable[Mapping[str, Any]] | pd.DataFrame, coverage: CoverageSpec) -> pd.DataFrame:
    """Count distinct event IDs in the declared date/group grid.

    Complete empty cells receive zero. Incomplete cells keep observed_count but
    count stays NaN. Repeated IDs may agree on local date and group; conflicting
    identities, undeclared groups and out-of-range events raise ValidationError.
    """
    if not isinstance(coverage, CoverageSpec):
        raise ValidationError("An explicit CoverageSpec is required")
    calendar = date_range(coverage.start, coverage.end)
    known_dates, groups, complete = set(calendar), set(coverage.groups), set(coverage.complete_dates)
    seen: dict[str, tuple[str, str, str]] = {}
    counts: Counter[tuple[str, str, str]] = Counter()
    rows = events.to_dict("records") if isinstance(events, pd.DataFrame) else events
    for event in rows:
        if not isinstance(event, Mapping):
            raise ValidationError("Events must be mappings with event_id, created_at, area and category")
        key, timestamp = event.get("event_id"), event.get("created_at")
        if not isinstance(key, str) or not key.strip():
            raise ValidationError("Every event needs a nonempty string identity")
        if not isinstance(timestamp, str) or not timestamp.strip():
            raise ValidationError("Every event needs a timestamp string")
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone(ZoneInfo(coverage.timezone))
            created = parsed.date().isoformat()
            group = event["area"], event["category"]
            if any(not isinstance(v, str) or not v.strip() for v in group):
                raise ValidationError("Group labels must be nonempty strings")
        except (KeyError, TypeError, ValueError) as exc:
            raise ValidationError("Event requires a valid created_at, area and category") from exc
        if created not in known_dates or group not in groups:
            raise ValidationError("Event date or group is outside the declared panel")
        identity = created, *group
        if key in seen and seen[key] != identity:
            raise ValidationError("Conflicting event identity requires explicit revision resolution")
        if key not in seen:
            counts[identity] += 1
            seen[key] = identity
    return pd.DataFrame(
        [
            dict(
                date=day,
                area=area,
                category=category,
                count=counts[day, area, category] if day in complete else np.nan,
                observed_count=counts[day, area, category],
                complete=day in complete,
            )
            for day in calendar
            for area, category in coverage.groups
        ]
    )


def validate_panel(panel: pd.DataFrame) -> tuple[tuple[str, str], ...]:
    """Validate an explicit dense panel and return its declared group order."""
    if not isinstance(panel, pd.DataFrame) or panel.empty or not {"date", *GROUP, "count", "complete"} <= set(panel):
        raise ValidationError("A nonempty panel with date, area, category, count and complete is required")
    if panel[["date", *GROUP]].isna().any().any() or panel.duplicated(["date", *GROUP]).any():
        raise ValidationError("Panel keys must be present and unique")
    if any(not isinstance(v, str) or not v.strip() for v in panel[GROUP].to_numpy().flat):
        raise ValidationError("Group labels must be nonempty strings")
    days = sorted(panel.date.unique())
    for value in days:
        as_date(value)
    groups = tuple(map(tuple, panel[GROUP].drop_duplicates().to_numpy()))
    if days != list(date_range(days[0], days[-1])) or not (panel.groupby("date").size() == len(groups)).all():
        raise ValidationError("Panel must contain every declared group on consecutive calendar dates")
    if not all(isinstance(v, (bool, np.bool_)) for v in panel.complete):
        raise ValidationError("Completeness must be explicitly boolean")
    if not (panel.groupby("date").complete.nunique() == 1).all():
        raise ValidationError("Completeness must agree for all groups on each date")
    try:
        values = panel["count"].to_numpy(dtype=float)
    except (ValueError, TypeError) as exc:
        raise ValidationError("Counts must be numeric or missing") from exc
    mask = panel.complete.to_numpy(dtype=bool)
    if (
        not np.isnan(values[~mask]).all()
        or not np.isfinite(values[mask]).all()
        or (values[mask] < 0).any()
        or (values[mask] % 1 != 0).any()
    ):
        raise ValidationError("Complete counts must be nonnegative integers; incomplete counts must be missing")
    return groups
