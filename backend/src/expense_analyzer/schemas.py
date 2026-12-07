from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class StatementHeader(BaseModel):
    account: str | None = None
    period: str | None = None
    currency: str | None = None
    raw: dict[str, str] = Field(default_factory=dict)


class Transaction(BaseModel):
    id: str
    date: str
    description: str
    amount: float
    balance: float | None = None
    type: Literal["income", "expense", "unknown"] = "unknown"
    raw: dict[str, Any] = Field(default_factory=dict)


class ParseResponse(BaseModel):
    header: StatementHeader
    transactions: list[Transaction]
    warnings: list[str] = Field(default_factory=list)


class ExtractRequest(BaseModel):
    transactions: list[dict[str, str]]  # expects id, description
    system_prompt: str | None = None


class Extraction(BaseModel):
    id: str
    payee: str
    channel: str
    category: str
    confidence: float | None = None


class ExtractResponse(BaseModel):
    extractions: list[Extraction]


class GoalInput(BaseModel):
    goal_amount: float = Field(gt=0)
    current_savings: float = Field(default=0, ge=0)
    monthly_target: float | None = Field(default=None, gt=0)


class ReviewedTransaction(Transaction):
    payee: str | None = None
    channel: str | None = None
    category: str | None = None


class AnalyzeRequest(BaseModel):
    transactions: list[ReviewedTransaction]
    goal: GoalInput | None = None


class CategorySummary(BaseModel):
    category: str
    total: float
    count: int
    share: float


class MonthSummary(BaseModel):
    month: str
    income: float
    expense: float
    net: float


class RecurringPayment(BaseModel):
    payee: str
    category: str
    average_amount: float
    cadence: str
    occurrences: int
    next_expected_date: str | None = None
    reason: str


class UnusualTransaction(BaseModel):
    id: str
    date: str
    description: str
    amount: float
    payee: str | None = None
    category: str | None = None
    reason: str


class SavingsRate(BaseModel):
    income: float
    expense: float
    net: float
    savings_rate: float | None = None


class BudgetItem(BaseModel):
    category: str
    historical_median: float
    suggested_budget: float
    actual: float
    over_budget: bool


class GoalTimeline(BaseModel):
    goal_amount: float
    current_savings: float
    remaining: float
    observed_monthly_savings: float | None = None
    suggested_monthly_savings: float | None = None
    target_monthly_savings: float | None = None
    months_by_observed: int | None = None
    months_by_suggested: int | None = None
    months_by_target: int | None = None
    date_by_observed: str | None = None
    date_by_suggested: str | None = None
    date_by_target: str | None = None


class AnalyzeResponse(BaseModel):
    summary: SavingsRate
    by_category: list[CategorySummary]
    by_month: list[MonthSummary]
    recurring: list[RecurringPayment]
    unusual: list[UnusualTransaction]
    budget: list[BudgetItem]
    goal_timeline: GoalTimeline | None = None


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    currency: str = "NPR"
    analysis: AnalyzeResponse


class AskResponse(BaseModel):
    answer: str
