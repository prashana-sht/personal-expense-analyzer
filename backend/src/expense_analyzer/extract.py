from __future__ import annotations

import hashlib
import json
from typing import Any

import httpx

from .categories import CATEGORIES, normalize_category
from .clean import clean_description, llm_payload_for_transactions
from .llm_client import LLMClient
from .schemas import Extraction

SYSTEM_PROMPT = """You extract transaction metadata.
Return ONLY JSON: {"extractions":[{"id":"...","payee":"...","channel":"...","category":"...","confidence":0.0}]}
Rules:
- Use only the provided cleaned descriptions. Do not guess amounts or balances.
- category must be one of the fixed list provided.
- payee: merchant/person/entity name, short.
- channel: one of Card, Bank Transfer, Cash, Direct Debit, Online, Mobile, Check, Other.
- confidence: 0 to 1.
"""

_cache: dict[str, Extraction] = {}

# Order matters: more specific hints first so "BOOKSTORE" lands in Education, not Shopping.
_CATEGORY_HINTS: list[tuple[str, tuple[str, ...]]] = [
    ("Income", ("payroll", "salary", "deposit", "interest earned")),
    ("Housing", ("rent", "mortgage", "apartment")),
    ("Utilities", ("utility", "power", "electric", "water", "internet", "mobile bill")),
    ("Groceries", ("grocery", "supermarket", "mart")),
    ("Food", ("restaurant", "cafe", "diner", "coffee", "pizza", "food")),
    ("Transport", ("uber", "lyft", "taxi", "fuel", "petrol", "bus", "train", "flight")),
    ("Health", ("pharmacy", "hospital", "clinic", "doctor", "dental", "gym")),
    ("Subscriptions", ("netflix", "spotify", "subscription", "membership")),
    ("Education", ("book", "tuition", "school", "course", "education")),
    ("Clothes", ("clothing", "apparel", "fashion", "shoes")),
    ("Shopping", ("amazon", "marketplace", "store", "mall", "shop")),
    ("Transfers", ("transfer", "savings")),
    ("Fees", ("fee", "fine", "penalty")),
]


def _cache_key(cleaned: str) -> str:
    return hashlib.sha256(cleaned.lower().strip().encode("utf-8")).hexdigest()


def _guess_category(text: str) -> str:
    for category, keywords in _CATEGORY_HINTS:
        if any(k in text for k in keywords):
            return category
    return "Other"


def _fallback(tx_id: str, cleaned: str) -> Extraction:
    text = cleaned.lower()
    channel = "Other"
    if any(k in text for k in ["card", "pos", "visa", "mastercard"]):
        channel = "Card"
    elif any(k in text for k in ["transfer", "ach", "wire"]):
        channel = "Bank Transfer"
    elif any(k in text for k in ["atm", "cash"]):
        channel = "Cash"
    elif any(k in text for k in ["direct debit", "autopay"]):
        channel = "Direct Debit"
    elif any(k in text for k in ["online", "web"]):
        channel = "Online"
    return Extraction(id=tx_id, payee="Unknown", channel=channel, category=_guess_category(text), confidence=0.0)


def _parse_extractions(payload: Any, ids: list[str]) -> dict[str, Extraction]:
    items = payload.get("extractions") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        return {}
    out: dict[str, Extraction] = {}
    valid_ids = set(ids)
    for item in items:
        if not isinstance(item, dict):
            continue
        tx_id = str(item.get("id", ""))
        if tx_id not in valid_ids:
            continue
        conf = item.get("confidence")
        try:
            conf_f = float(conf) if conf is not None else None
        except Exception:
            conf_f = None
        if conf_f is not None:
            conf_f = max(0.0, min(1.0, conf_f))
        out[tx_id] = Extraction(
            id=tx_id,
            payee=str(item.get("payee") or "Unknown").strip()[:80] or "Unknown",
            channel=str(item.get("channel") or "Other").strip()[:40] or "Other",
            category=normalize_category(str(item.get("category") or "Other")),
            confidence=conf_f,
        )
    return out


async def extract_transactions(
    transactions: list[dict[str, str]],
    client: LLMClient | None = None,
    system_prompt: str | None = None,
) -> list[Extraction]:
    # transactions: [{"id","description"}]
    payload = llm_payload_for_transactions(transactions)
    results: dict[str, Extraction] = {}
    to_query: list[dict[str, str]] = []

    for item in payload:
        tx_id = item["id"]
        cleaned = item["cleaned_description"]
        key = _cache_key(cleaned)
        if key in _cache:
            cached = _cache[key]
            results[tx_id] = cached.model_copy(update={"id": tx_id})
        else:
            to_query.append(item)

    if to_query:
        llm = client or LLMClient()
        prompt = system_prompt.strip() if system_prompt and system_prompt.strip() else SYSTEM_PROMPT
        user = json.dumps({"categories": CATEGORIES, "transactions": to_query}, ensure_ascii=False)
        try:
            raw = await llm.chat_json(prompt, user)
        except RuntimeError as exc:
            # Configuration failures should be reported to the caller rather
            # than silently converted into guessed metadata.
            raise ValueError(str(exc)) from exc
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:500].strip() or exc.response.reason_phrase
            raise RuntimeError(
                f"LLM provider returned HTTP {exc.response.status_code}: {detail}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Could not reach the LLM provider: {exc}") from exc
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"LLM provider returned an invalid response: {exc}") from exc
        parsed = _parse_extractions(raw, [t["id"] for t in to_query])
        if not parsed:
            raise RuntimeError("LLM provider returned no usable transaction extractions")

        for item in to_query:
            tx_id = item["id"]
            cleaned = item["cleaned_description"]
            ext = parsed.get(tx_id) or _fallback(tx_id, cleaned)
            _cache[_cache_key(cleaned)] = ext.model_copy(update={"id": ""})
            results[tx_id] = ext

    # Preserve input order
    ordered: list[Extraction] = []
    for t in transactions:
        tx_id = str(t.get("id", ""))
        if tx_id in results:
            ordered.append(results[tx_id])
        else:
            ordered.append(_fallback(tx_id, clean_description(str(t.get("description", "")))))
    return ordered
