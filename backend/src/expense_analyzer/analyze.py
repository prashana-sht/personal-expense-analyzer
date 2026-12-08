from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from statistics import median

import pandas as pd

from .schemas import (
    AnalyzeResponse,
    BudgetItem,
    CategorySummary,
    MonthSummary,
    RecurringPayment,
    SavingsRate,
    UnusualTransaction,
)
from .categories import normalize_category


def _to_df(transactions: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(transactions)
    if df.empty:
        return df
    # Bank exports mix date-only and date-time strings; infer per value.
    df["date"] = pd.to_datetime(df["date"], errors="coerce", format="mixed")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    df["category"] = df.get("category", "Other").fillna("Other").map(normalize_category)
    df["payee"] = df.get("payee", "Unknown").fillna("Unknown").astype(str)
    df["description"] = df.get("description", "").fillna("").astype(str)
    df["type"] = df.get("type", "unknown").fillna("unknown").astype(str)
    # normalize type by amount when unknown
    df.loc[(df["type"] == "unknown") & (df["amount"] > 0), "type"] = "income"
    df.loc[(df["type"] == "unknown") & (df["amount"] < 0), "type"] = "expense"
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df.loc[df["month"] == "NaT", "month"] = "unknown"
    return df


def compute_summary(df: pd.DataFrame) -> SavingsRate:
    if df.empty:
        return SavingsRate(income=0.0, expense=0.0, net=0.0, savings_rate=None)
    income = float(df.loc[df["amount"] > 0, "amount"].sum())
    expense = float(-df.loc[df["amount"] < 0, "amount"].sum())
    net = income - expense
    rate = (net / income) if income > 0 else None
    return SavingsRate(income=round(income, 2), expense=round(expense, 2), net=round(net, 2), savings_rate=round(rate, 4) if rate is not None else None)


def by_category(df: pd.DataFrame) -> list[CategorySummary]:
    if df.empty:
        return []
    spend = df[df["amount"] < 0].copy()
    if spend.empty:
        return []
    spend["abs_amount"] = -spend["amount"]
    grouped = spend.groupby("category", dropna=False)["abs_amount"].agg(["sum", "count"]).reset_index()
    total = float(grouped["sum"].sum()) or 1.0
    items = [
        CategorySummary(
            category=str(r["category"]),
            total=round(float(r["sum"]), 2),
            count=int(r["count"]),
            share=round(float(r["sum"]) / total, 4),
        )
        for _, r in grouped.iterrows()
    ]
    return sorted(items, key=lambda x: x.total, reverse=True)


def by_month(df: pd.DataFrame) -> list[MonthSummary]:
    if df.empty:
        return []
    g = df[df["month"] != "unknown"].copy()
    if g.empty:
        return []
    rows = []
    for month, part in g.groupby("month"):
        income = float(part.loc[part["amount"] > 0, "amount"].sum())
        expense = float(-part.loc[part["amount"] < 0, "amount"].sum())
        rows.append(MonthSummary(month=str(month), income=round(income, 2), expense=round(expense, 2), net=round(income - expense, 2)))
    return sorted(rows, key=lambda r: r.month)


def detect_recurring(df: pd.DataFrame) -> list[RecurringPayment]:
    if df.empty:
        return []
    spend = df[df["amount"] < 0].copy()
    if spend.empty:
        return []
    spend["abs_amount"] = -spend["amount"]
    spend["payee_norm"] = spend["payee"].str.lower().str.strip()
    spend = spend[spend["payee_norm"] != ""]

    recurring: list[RecurringPayment] = []
    for (payee, category), part in spend.groupby(["payee_norm", "category"]):
        if len(part) < 2:
            continue
        part = part.sort_values("date")
        amounts = part["abs_amount"].tolist()
        avg = float(sum(amounts) / len(amounts))
        if avg <= 0:
            continue
        max_dev = max(abs(a - avg) / avg for a in amounts)
        if max_dev > 0.2:
            continue
        dates = [d for d in part["date"].tolist() if pd.notna(d)]
        cadence = "irregular"
        next_date = None
        if len(dates) >= 2:
            diffs = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
            med = median(diffs)
            if 25 <= med <= 35:
                cadence = "monthly"
                next_date = (dates[-1] + pd.Timedelta(days=30)).date().isoformat()
            elif 6 <= med <= 8:
                cadence = "weekly"
                next_date = (dates[-1] + pd.Timedelta(days=7)).date().isoformat()
            else:
                cadence = f"~{int(med)} days"
                next_date = (dates[-1] + pd.Timedelta(days=int(med))).date().isoformat()
        recurring.append(
            RecurringPayment(
                payee=str(part["payee"].iloc[-1]),
                category=str(category),
                average_amount=round(avg, 2),
                cadence=cadence,
                occurrences=int(len(part)),
                next_expected_date=next_date,
                reason=f"Same payee/category in {len(part)} transactions with similar amount (<=20% deviation).",
            )
        )
    return sorted(recurring, key=lambda r: r.average_amount, reverse=True)


def detect_unusual(df: pd.DataFrame) -> list[UnusualTransaction]:
    if df.empty:
        return []
    spend = df[df["amount"] < 0].copy()
    if spend.empty:
        return []
    spend["abs_amount"] = -spend["amount"]
    unusual: list[UnusualTransaction] = []
    cat_stats = spend.groupby("category")["abs_amount"].agg(["mean", "std", "count"]).to_dict("index")
    seen_payees = set()

    for _, r in spend.sort_values("date").iterrows():
        reasons = []
        cat = str(r.get("category", "Other"))
        amt = float(r["abs_amount"])
        stats = cat_stats.get(cat, {"mean": 0.0, "std": 0.0, "count": 0})
        mean = float(stats.get("mean", 0.0) or 0.0)
        std = float(stats.get("std", 0.0) or 0.0)
        count = int(stats.get("count", 0) or 0)
        if count >= 4 and std > 0:
            z = (amt - mean) / std
            if z >= 2.5 and amt >= mean * 1.5:
                reasons.append(f"Amount is {z:.1f} std dev above {cat} average.")
        elif count >= 2 and mean > 0 and amt >= mean * 2.5:
            reasons.append(f"Amount is >=2.5x the {cat} average.")

        payee_norm = str(r.get("payee", "Unknown")).lower().strip()
        if payee_norm and payee_norm not in seen_payees and amt >= 200 and mean > 0 and amt >= mean * 2:
            reasons.append("First-time payee with unusually high amount.")
        if payee_norm:
            seen_payees.add(payee_norm)

        if reasons:
            unusual.append(
                UnusualTransaction(
                    id=str(r.get("id")),
                    date=r["date"].date().isoformat() if pd.notna(r["date"]) else str(r.get("date", "")),
                    description=str(r.get("description", "")),
                    amount=round(float(r.get("amount", 0.0)), 2),
                    payee=str(r.get("payee")) if r.get("payee") else None,
                    category=cat,
                    reason=" ".join(reasons),
                )
            )
    # Highest absolute amount first, cap noise
    unusual = sorted(unusual, key=lambda x: abs(x.amount), reverse=True)[:20]
    return unusual


def suggest_budget(df: pd.DataFrame, buffer: float = 0.1) -> list[BudgetItem]:
    if df.empty:
        return []
    spend = df[(df["amount"] < 0) & (df["month"] != "unknown")].copy()
    if spend.empty:
        return []
    spend["abs_amount"] = -spend["amount"]
    monthly_cat = spend.groupby(["month", "category"])["abs_amount"].sum().reset_index()
    medians = monthly_cat.groupby("category")["abs_amount"].median().to_dict()
    actuals = spend.groupby("category")["abs_amount"].sum().to_dict()
    # Normalize actual to monthly average for fair comparison if multiple months
    month_count = max(1, spend["month"].nunique())
    items = []
    for cat, med in medians.items():
        suggested = float(med) * (1 + buffer)
        actual_monthly_avg = float(actuals.get(cat, 0.0)) / month_count
        items.append(
            BudgetItem(
                category=str(cat),
                historical_median=round(float(med), 2),
                suggested_budget=round(suggested, 2),
                actual=round(actual_monthly_avg, 2),
                over_budget=actual_monthly_avg > suggested,
            )
        )
    return sorted(items, key=lambda x: x.suggested_budget, reverse=True)


def analyze(transactions: list[dict]) -> AnalyzeResponse:
    df = _to_df(transactions)
    return AnalyzeResponse(
        summary=compute_summary(df),
        by_category=by_category(df),
        by_month=by_month(df),
        recurring=detect_recurring(df),
        unusual=detect_unusual(df),
        budget=suggest_budget(df),
        goal_timeline=None,
    )
