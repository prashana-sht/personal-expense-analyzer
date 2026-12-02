from fastapi.testclient import TestClient

from expense_analyzer.main import app

client = TestClient(app)


def test_analyze_goal_uses_monthly_income():
    txs = [
        {"id": "1", "date": "2026-01-01", "description": "Salary", "amount": 3000, "type": "income", "category": "Income", "payee": "ACME"},
        {"id": "2", "date": "2026-01-02", "description": "Rent", "amount": -1000, "type": "expense", "category": "Housing", "payee": "Landlord"},
        {"id": "3", "date": "2026-02-01", "description": "Salary", "amount": 3000, "type": "income", "category": "Income", "payee": "ACME"},
        {"id": "4", "date": "2026-02-02", "description": "Rent", "amount": -1000, "type": "expense", "category": "Housing", "payee": "Landlord"},
    ]
    res = client.post(
        "/api/v1/statements/analyze",
        json={"transactions": txs, "goal": {"goal_amount": 5000, "current_savings": 0}},
    )
    assert res.status_code == 200
    timeline = res.json()["goal_timeline"]
    # monthly income 3000 - suggested monthly budget (1000 * 1.1) = 1900
    assert timeline["suggested_monthly_savings"] == 1900.0
