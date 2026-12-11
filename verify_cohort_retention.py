from datetime import date, timedelta

import numpy as np
import pandas as pd


def verify_cohort_retention(
    events: pd.DataFrame,
    cutoff_date: date,
    max_week: int = 4,
) -> pd.DataFrame:
    df = events.copy()
    df["event_ts"] = pd.to_datetime(df["event_time"], utc=True)
    df["event_date"] = df["event_ts"].dt.date
    df = df[df["event_date"] <= cutoff_date]

    signups = df[df["event_type"] == "signup"]
    first_signup = (
        signups.groupby("user_id", as_index=False)["event_date"]
        .min()
        .rename(columns={"event_date": "first_signup_date"})
    )
    first_signup["cohort_week"] = first_signup["first_signup_date"].apply(
        lambda d: d - timedelta(days=d.weekday())
    )

    cohort_sizes = (
        first_signup.groupby("cohort_week", as_index=False)["user_id"]
        .nunique()
        .rename(columns={"user_id": "cohort_size"})
    )

    rows = []
    for _, c_row in cohort_sizes.iterrows():
        c_week = c_row["cohort_week"]
        c_size = int(c_row["cohort_size"])
        for k in range(max_week + 1):
            p_start = c_week + timedelta(days=7 * k)
            p_end = c_week + timedelta(days=7 * (k + 1) - 1)
            is_censored = cutoff_date < p_end
            rows.append(
                {
                    "cohort_week": c_week,
                    "week_num": k,
                    "cohort_size": c_size,
                    "period_start_date": p_start,
                    "period_end_date": p_end,
                    "is_right_censored": is_censored,
                }
            )
    grid = pd.DataFrame(rows)

    active = df[["user_id", "event_date"]].drop_duplicates().copy()
    active["activity_week"] = active["event_date"].apply(
        lambda d: d - timedelta(days=d.weekday())
    )
    active_weeks = active[["user_id", "activity_week"]].drop_duplicates()

    joined = first_signup[["user_id", "cohort_week"]].merge(
        active_weeks, on="user_id", how="inner"
    )
    joined["week_num"] = joined.apply(
        lambda r: (r["activity_week"] - r["cohort_week"]).days // 7, axis=1
    )
    valid = joined[
        (joined["activity_week"] >= joined["cohort_week"])
        & (joined["week_num"].between(0, max_week))
    ]

    retained = (
        valid.groupby(["cohort_week", "week_num"], as_index=False)["user_id"]
        .nunique()
        .rename(columns={"user_id": "retained_users"})
    )

    out = grid.merge(retained, on=["cohort_week", "week_num"], how="left")
    out["retained_users"] = np.where(
        out["is_right_censored"],
        np.nan,
        out["retained_users"].fillna(0.0),
    )
    out["retention_rate"] = np.where(
        out["is_right_censored"],
        np.nan,
        np.where(
            out["cohort_size"] > 0,
            out["retained_users"] / out["cohort_size"],
            np.nan,
        ),
    )
    return out.sort_values(["cohort_week", "week_num"]).reset_index(drop=True)


if __name__ == "__main__":
    sample_events = pd.DataFrame(
        [
            {"user_id": "u1", "event_time": "2026-11-16 09:00:00Z", "event_type": "signup"},
            {"user_id": "u1", "event_time": "2026-11-23 10:00:00Z", "event_type": "active"},
            {"user_id": "u1", "event_time": "2026-11-25 14:30:00Z", "event_type": "active"},
            {"user_id": "u1", "event_time": "2026-12-07 08:00:00Z", "event_type": "active"},
            {"user_id": "u2", "event_time": "2026-11-18 12:00:00Z", "event_type": "signup"},
            {"user_id": "u3", "event_time": "2026-11-30 11:00:00Z", "event_type": "signup"},
            {"user_id": "u1", "event_time": "2026-12-09 16:00:00Z", "event_type": "active"},
        ]
    )

    result = verify_cohort_retention(sample_events, cutoff_date=date(2026, 12, 7))
    print(result.to_string(index=False))

    nov16_w1 = result[
        (result["cohort_week"] == date(2026, 11, 16)) & (result["week_num"] == 1)
    ].iloc[0]
    assert nov16_w1["retained_users"] == 1.0
    assert np.isclose(nov16_w1["retention_rate"], 0.5)

    nov30_w1 = result[
        (result["cohort_week"] == date(2026, 11, 30)) & (result["week_num"] == 1)
    ].iloc[0]
    assert bool(nov30_w1["is_right_censored"]) is True
    assert np.isnan(nov30_w1["retention_rate"])
