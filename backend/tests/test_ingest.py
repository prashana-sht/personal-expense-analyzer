from expense_analyzer.ingest import parse_csv

CSV = """ID,TRANSACTION DATE,DESCRIPTION,WITHDRAW,DEPOSIT,BALANCE
1,2026-01-01,Coffee,4.50,,1000.00
2,2026-01-02,Salary,,2500.00,3500.00
"""


def test_withdraw_column_is_an_expense():
    txs = parse_csv(CSV.encode()).transactions
    assert txs[0].amount == -4.50
    assert txs[0].type == "expense"
    assert txs[1].amount == 2500.00
    assert txs[1].type == "income"
