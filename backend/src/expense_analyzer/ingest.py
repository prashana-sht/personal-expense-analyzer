from __future__ import annotations

import csv
import io
from typing import Any

import pandas as pd

from .schemas import ParseResponse, StatementHeader, Transaction

HEADER_KEYS = {
    "account": {"account", "account name", "account number", "acct"},
    "period": {"period", "statement period", "date range"},
    "currency": {"currency", "ccy"},
}

DATE_COLS = {"date", "transaction date", "posted date", "posting date"}
DESC_COLS = {"description", "details", "narration", "merchant", "payee", "memo", "name"}
AMOUNT_COLS = {"amount", "transaction amount", "amt", "value"}
DEBIT_COLS = {"debit", "withdraw", "withdrawal", "withdrawals", "spent", "expense"}
CREDIT_COLS = {"credit", "deposit", "received", "income"}
BALANCE_COLS = {"balance", "running balance", "closing balance"}
TYPE_COLS = {"type", "transaction type", "dr/cr", "drcr", "dr cr"}


def _find_col(columns: list[str], candidates: set[str]) -> str | None:
    lower = {c.lower().strip(): c for c in columns}
    for c in candidates:
        if c in lower:
            return lower[c]
    return None


def _parse_amount(row: dict[str, Any], amount_col: str | None, debit_col: str | None, credit_col: str | None) -> float | None:
    def to_num(v: Any) -> float | None:
        if v is None:
            return None
        s = str(v).strip().replace(",", "")
        if s == "" or s.lower() == "nan":
            return None
        s = s.replace("$", "").replace("£", "").replace("€", "")
        # Handle parentheses as negative
        if s.startswith("(") and s.endswith(")"):
            s = "-" + s[1:-1]
        try:
            return float(s)
        except ValueError:
            return None

    if amount_col:
        val = to_num(row.get(amount_col))
        if val is not None:
            # If there's a type column hint, handled later; keep sign as-is.
            return val
    debit = to_num(row.get(debit_col)) if debit_col else None
    credit = to_num(row.get(credit_col)) if credit_col else None
    if debit is not None and debit != 0:
        return -abs(debit)
    if credit is not None and credit != 0:
        return abs(credit)
    if debit == 0 and credit == 0:
        return 0.0
    return None


def _detect_type(amount: float, row: dict[str, Any], type_col: str | None) -> str:
    if type_col:
        raw = str(row.get(type_col, "")).lower()
        normalized = raw.strip().replace(".", "")
        if normalized in {"cr", "credit", "deposit", "income"}:
            return "income" if amount >= 0 else "expense"
        if normalized in {"dr", "db", "debit", "withdrawal", "expense"}:
            return "expense"
    if amount > 0:
        return "income"
    if amount < 0:
        return "expense"
    return "unknown"


def parse_csv(content: bytes) -> ParseResponse:
    warnings: list[str] = []
    text = content.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()

    # Heuristic: header is key/value lines before the transaction table.
    header_raw: dict[str, str] = {}
    table_start = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        # Detect table start: line containing common column names and commas
        lower = stripped.lower()
        if "," in stripped and any(k in lower for k in ["date", "description", "amount", "debit", "credit"]):
            table_start = i
            break
        # key,value or key: value
        if "," in stripped:
            parts = [p.strip() for p in stripped.split(",", 1)]
            if len(parts) == 2 and parts[0] and parts[1] and len(parts[0]) < 40:
                header_raw[parts[0]] = parts[1]
        elif ":" in stripped:
            parts = [p.strip() for p in stripped.split(":", 1)]
            if len(parts) == 2 and parts[0] and parts[1] and len(parts[0]) < 40:
                header_raw[parts[0]] = parts[1]

    header = StatementHeader(raw=header_raw)
    for k, v in header_raw.items():
        lk = k.lower().strip()
        if lk in HEADER_KEYS["account"] or "account" in lk:
            header.account = header.account or v
        if lk in HEADER_KEYS["period"] or "period" in lk:
            header.period = header.period or v
        if lk in HEADER_KEYS["currency"] or "currency" in lk:
            header.currency = header.currency or v

    table_text = "\n".join(lines[table_start:])
    if not table_text.strip():
        return ParseResponse(header=header, transactions=[], warnings=["No transaction table found."])

    try:
        df = pd.read_csv(io.StringIO(table_text))
    except Exception as e:
        # fallback csv reader
        try:
            reader = csv.DictReader(io.StringIO(table_text))
            df = pd.DataFrame(list(reader))
        except Exception:
            return ParseResponse(header=header, transactions=[], warnings=[f"Failed to parse CSV: {e}"])

    if df.empty:
        return ParseResponse(header=header, transactions=[], warnings=["Transaction table is empty."])

    cols = [str(c) for c in df.columns]
    date_col = _find_col(cols, DATE_COLS)
    desc_col = _find_col(cols, DESC_COLS)
    amount_col = _find_col(cols, AMOUNT_COLS)
    debit_col = _find_col(cols, DEBIT_COLS)
    credit_col = _find_col(cols, CREDIT_COLS)
    balance_col = _find_col(cols, BALANCE_COLS)
    type_col = _find_col(cols, TYPE_COLS)

    if not date_col:
        warnings.append("Missing date column; used row index as placeholder.")
    if not desc_col:
        warnings.append("Missing description column; used empty description.")
    if not amount_col and not (debit_col or credit_col):
        warnings.append("Missing amount/debit/credit columns; amounts set to 0.")

    transactions: list[Transaction] = []
    for idx, (_, row) in enumerate(df.iterrows(), start=1):
        row_dict = {str(k): (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
        date_val = str(row_dict.get(date_col, "")).strip() if date_col else str(idx)
        desc_val = str(row_dict.get(desc_col, "")).strip() if desc_col else ""
        amount = _parse_amount(row_dict, amount_col, debit_col, credit_col)
        if amount is None:
            amount = 0.0
            warnings.append(f"Row {idx}: could not parse amount; set to 0.")
        # Many bank exports store amount as an unsigned value and use DrCr
        # to indicate direction. Normalize those values for downstream analysis.
        if type_col and amount_col:
            direction = str(row_dict.get(type_col, "")).strip().lower().replace(".", "")
            if direction in {"dr", "db", "debit", "withdrawal", "expense"}:
                amount = -abs(amount)
            elif direction in {"cr", "credit", "deposit", "income"}:
                amount = abs(amount)
        bal_raw = row_dict.get(balance_col) if balance_col else None
        balance = None
        if bal_raw is not None and str(bal_raw).strip() != "":
            try:
                balance = float(str(bal_raw).replace(",", "").replace("$", "").replace("£", "").replace("€", ""))
            except ValueError:
                balance = None
        tx_type = _detect_type(amount, row_dict, type_col)
        transactions.append(
            Transaction(
                id=f"tx-{idx}",
                date=date_val,
                description=desc_val,
                amount=amount,
                balance=balance,
                type=tx_type,
                raw={k: str(v) for k, v in row_dict.items() if v is not None},
            )
        )

    # Deduplicate warnings a bit
    if len(warnings) > 8:
        warnings = warnings[:7] + [f"... and {len(warnings) - 7} more warnings"]
    return ParseResponse(header=header, transactions=transactions, warnings=warnings)
