from expense_analyzer.clean import clean_description, llm_payload_for_transactions


def test_clean_description_removes_sensitive_tokens():
    raw = "ACME CARD 1234 2026-03-01 REF 998877 $1,234.56 BAL 9000.00"
    cleaned = clean_description(raw)
    lowered = cleaned.lower()
    for token in ["1234", "998877", "1,234.56", "9000", "$", "bal", "ref"]:
        assert token.lower() not in lowered
    assert "acme" in lowered


def test_llm_payload_only_has_id_and_cleaned_description():
    txs = [{"id": "tx-1", "description": "Rent 1400.00 ACCT 5555", "amount": -1400.0, "balance": 100.0}]
    payload = llm_payload_for_transactions(txs)
    assert payload == [{"id": "tx-1", "cleaned_description": payload[0]["cleaned_description"]}]
    assert "1400" not in payload[0]["cleaned_description"]
    assert "5555" not in payload[0]["cleaned_description"]
