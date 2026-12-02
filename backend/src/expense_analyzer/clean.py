import re

# Privacy boundary: only cleaned description text may be sent to the LLM.
# Never include amounts, balances, account numbers, card digits, or long refs.

_AMOUNT_RE = re.compile(r"(?<![A-Za-z])[-+]?\$?\d[\d,]*(?:\.\d+)?(?![A-Za-z])")
_LONG_NUM_RE = re.compile(r"\b\d{4,}\b")
_ACCOUNT_LIKE_RE = re.compile(
    r"\b(?:acct|account|a/c|iban|card|bal|balance|ref|reference|txn|transaction)\b\s*[:#-]?\s*\w+",
    re.IGNORECASE,
)
_DATE_RE = re.compile(r"\b\d{1,4}[/-]\d{1,2}[/-]\d{1,4}\b")
_NON_TEXT_RE = re.compile(r"[^A-Za-z\s/&'-]")
_WS_RE = re.compile(r"\s+")


def clean_description(description: str) -> str:
    text = description or ""
    text = _ACCOUNT_LIKE_RE.sub(" ", text)
    text = _DATE_RE.sub(" ", text)
    text = _LONG_NUM_RE.sub(" ", text)
    text = _AMOUNT_RE.sub(" ", text)
    text = _NON_TEXT_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    # Keep it short and generic; enough for payee/channel/category inference.
    words = text.split()
    if len(words) > 12:
        text = " ".join(words[:12])
    return text or "unknown merchant"


def llm_payload_for_transactions(transactions: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        {"id": str(t.get("id", "")), "cleaned_description": clean_description(str(t.get("description", "")))}
        for t in transactions
    ]
