CATEGORIES: list[str] = [
    "Housing",
    "Utilities",
    "Groceries",
    "Dining",
    "Food",
    "Transport",
    "Health",
    "Shopping",
    "Clothes",
    "Entertainment",
    "Subscriptions",
    "Education",
    "Personal Care",
    "Income",
    "Transfers",
    "Fees",
    "Other",
]

CATEGORY_SET = {c.lower(): c for c in CATEGORIES}


def normalize_category(value: str | None) -> str:
    if not value:
        return "Other"
    return CATEGORY_SET.get(value.strip().lower(), "Other")
