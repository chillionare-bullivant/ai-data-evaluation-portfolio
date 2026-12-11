"""Calendar-aware seven-day conversion rate for event-level data.

Input rows have event_ts, user_id, and event_type columns. Conversion rate is
the number of distinct users with both a click and conversion in a trailing
seven-calendar-day window divided by distinct clickers in that window.
Timestamps are interpreted as UTC; duplicate user/day/type rows are ignored.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def rolling_conversion_7d(events: pd.DataFrame) -> pd.DataFrame:
    required = {"event_ts", "user_id", "event_type"}
    missing = required.difference(events.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    data = events.loc[:, ["event_ts", "user_id", "event_type"]].copy()
    data["event_ts"] = pd.to_datetime(data["event_ts"], utc=True, errors="raise")
    data = data.loc[data["event_type"].isin(["click", "conversion"])]
    data = data.dropna(subset=["user_id"])

    if data.empty:
        return pd.DataFrame(
            columns=["clickers", "converters", "conversion_rate"],
            index=pd.DatetimeIndex([], name="date"),
        ).astype({"clickers": "int64", "converters": "int64", "conversion_rate": "float64"})

    data["date"] = data["event_ts"].dt.floor("D")
    data = data.drop_duplicates(["date", "user_id", "event_type"])
    start, end = data["date"].min(), data["date"].max()
    dates = pd.date_range(start, end, freq="D", tz="UTC", name="date")

    clickers_by_day = {
        day: set(group.loc[group["event_type"] == "click", "user_id"])
        for day, group in data.groupby("date")
    }
    converters_by_day = {
        day: set(group.loc[group["event_type"] == "conversion", "user_id"])
        for day, group in data.groupby("date")
    }

    rows = []
    for day in dates:
        window_start = day - pd.Timedelta(days=6)
        clicks: set[object] = set()
        conversions: set[object] = set()
        for event_day in dates[(dates >= window_start) & (dates <= day)]:
            clicks.update(clickers_by_day.get(event_day, set()))
            conversions.update(converters_by_day.get(event_day, set()))

        click_count = len(clicks)
        converted_clickers = len(clicks & conversions)
        rows.append(
            (
                click_count,
                converted_clickers,
                converted_clickers / click_count if click_count else np.nan,
            )
        )

    return pd.DataFrame(
        rows, index=dates, columns=["clickers", "converters", "conversion_rate"]
    )
