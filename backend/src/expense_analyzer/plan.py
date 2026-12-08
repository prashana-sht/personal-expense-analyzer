from __future__ import annotations

from datetime import date
from math import ceil

import pandas as pd

from .schemas import GoalInput, GoalTimeline


def _months_to_date(months: int | None) -> str | None:
    if months is None:
        return None
    today = date.today()
    # approximate month add
    year = today.year + (today.month - 1 + months) // 12
    month = (today.month - 1 + months) % 12 + 1
    day = min(today.day, 28)
    return date(year, month, day).isoformat()


def _months_needed(remaining: float, monthly: float | None) -> int | None:
    if monthly is None or monthly <= 0:
        return None
    return max(0, ceil(remaining / monthly))


def compute_goal_timeline(goal: GoalInput, transactions: list[dict], suggested_monthly_savings: float | None) -> GoalTimeline:
    remaining = max(0.0, goal.goal_amount - goal.current_savings)

    df = pd.DataFrame(transactions)
    observed_monthly = None
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"], errors="coerce", format="mixed")
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
        df["month"] = df["date"].dt.to_period("M").astype(str)
        df = df[df["month"] != "NaT"]
        if not df.empty:
            monthly_net = df.groupby("month")["amount"].sum()
            if len(monthly_net) > 0:
                observed_monthly = float(monthly_net.mean())

    months_obs = _months_needed(remaining, observed_monthly)
    months_sug = _months_needed(remaining, suggested_monthly_savings)
    months_tgt = _months_needed(remaining, goal.monthly_target)

    return GoalTimeline(
        goal_amount=round(goal.goal_amount, 2),
        current_savings=round(goal.current_savings, 2),
        remaining=round(remaining, 2),
        observed_monthly_savings=round(observed_monthly, 2) if observed_monthly is not None else None,
        suggested_monthly_savings=round(suggested_monthly_savings, 2) if suggested_monthly_savings is not None else None,
        target_monthly_savings=round(goal.monthly_target, 2) if goal.monthly_target is not None else None,
        months_by_observed=months_obs,
        months_by_suggested=months_sug,
        months_by_target=months_tgt,
        date_by_observed=_months_to_date(months_obs),
        date_by_suggested=_months_to_date(months_sug),
        date_by_target=_months_to_date(months_tgt),
    )
