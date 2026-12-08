from expense_analyzer.analyze import analyze


def sample_txs():
    return [
        {"id": "1", "date": "2026-01-01", "description": "Salary", "amount": 3000, "type": "income", "category": "Income", "payee": "ACME"},
        {"id": "2", "date": "2026-01-02", "description": "Rent", "amount": -1000, "type": "expense", "category": "Housing", "payee": "Landlord"},
        {"id": "3", "date": "2026-01-10", "description": "Netflix", "amount": -15, "type": "expense", "category": "Subscriptions", "payee": "Netflix"},
        {"id": "4", "date": "2026-02-01", "description": "Salary", "amount": 3000, "type": "income", "category": "Income", "payee": "ACME"},
        {"id": "5", "date": "2026-02-02", "description": "Rent", "amount": -1000, "type": "expense", "category": "Housing", "payee": "Landlord"},
        {"id": "6", "date": "2026-02-10", "description": "Netflix", "amount": -15, "type": "expense", "category": "Subscriptions", "payee": "Netflix"},
        {"id": "7", "date": "2026-02-15", "description": "One-off", "amount": -900, "type": "expense", "category": "Shopping", "payee": "Electro"},
        {"id": "8", "date": "2026-01-20", "description": "Shop A", "amount": -30, "type": "expense", "category": "Shopping", "payee": "Shop A"},
        {"id": "9", "date": "2026-02-20", "description": "Shop B", "amount": -40, "type": "expense", "category": "Shopping", "payee": "Shop B"},
    ]


def test_savings_rate_and_totals():
    res = analyze(sample_txs())
    assert res.summary.income == 6000
    assert res.summary.expense == 3000
    assert res.summary.net == 3000
    assert res.summary.savings_rate is not None


def test_recurring_detected():
    res = analyze(sample_txs())
    payees = {r.payee for r in res.recurring}
    assert "Netflix" in payees or "Landlord" in payees


def test_unusual_has_reason():
    res = analyze(sample_txs())
    assert any(u.id == "7" for u in res.unusual)
    assert all(u.reason for u in res.unusual)


def test_by_month_handles_mixed_date_formats():
    txs = [
        {"id": "1", "date": "2026-11-01", "description": "a", "amount": 500, "type": "income", "category": "Income", "payee": "x"},
        {"id": "2", "date": "2026-11-21 20:26:12", "description": "b", "amount": -200, "type": "expense", "category": "Food", "payee": "y"},
    ]
    months = analyze(txs).by_month
    assert len(months) == 1
    assert (months[0].income, months[0].expense) == (500, 200)
