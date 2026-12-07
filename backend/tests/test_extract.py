import asyncio

from expense_analyzer.extract import extract_transactions


class FakeLLM:
    async def chat_json(self, system, user, timeout=30.0):
        return {
            "extractions": [
                {"id": "tx-1", "payee": "Netflix", "channel": "Online", "category": "Subscriptions", "confidence": 0.99},
                {"id": "tx-2", "payee": "Mystery", "channel": "Card", "category": "NotARealCategory", "confidence": 0.4},
            ]
        }


def test_extract_normalizes_category_and_preserves_ids():
    txs = [
        {"id": "tx-1", "description": "NETFLIX.COM SUBSCRIPTION"},
        {"id": "tx-2", "description": "WEIRD SHOP 123"},
    ]
    out = asyncio.run(extract_transactions(txs, client=FakeLLM()))
    assert [e.id for e in out] == ["tx-1", "tx-2"]
    assert out[0].category == "Subscriptions"
    assert out[1].category == "Other"


class FailingLLM:
    async def chat_json(self, system, user, timeout=30.0):
        raise RuntimeError("boom")


def test_extract_falls_back_on_llm_failure():
    txs = [{"id": "tx-1", "description": "CARD POS COFFEE"}]
    out = asyncio.run(extract_transactions(txs, client=FailingLLM()))
    assert out[0].id == "tx-1"
    assert out[0].category == "Food"
    assert out[0].payee == "Unknown"


def test_fallback_guesses_category_from_description():
    txs = [
        {"id": "t1", "description": "ACME CORP PAYROLL"},
        {"id": "t2", "description": "RENT PAYMENT APT 12B"},
        {"id": "t3", "description": "UBER TRIP 8X23"},
        {"id": "t4", "description": "UNKNOWN POS 993322"},
    ]
    out = asyncio.run(extract_transactions(txs, client=FailingLLM()))
    assert [e.category for e in out] == ["Income", "Housing", "Transport", "Other"]


class CaptureLLM:
    def __init__(self):
        self.system = None

    async def chat_json(self, system, user, timeout=30.0):
        self.system = system
        return {"extractions": []}


def test_extract_uses_custom_system_prompt():
    llm = CaptureLLM()
    txs = [{"id": "tx-prompt-1", "description": "UNSEEN MERCHANT ZZZ PROMPT TEST"}]
    asyncio.run(extract_transactions(txs, client=llm, system_prompt="  custom rules  "))
    assert llm.system == "custom rules"
