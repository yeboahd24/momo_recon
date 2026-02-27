import uuid
from datetime import date
from io import BytesIO

import pandas as pd

from app.models.transaction import Transaction, TransactionType
from app.utils.normalizer import clean_amount, clean_phone, parse_date

COLUMN_MAP = {
    "date": ["Date", "Transaction Date", "TransDate"],
    "amount": ["Amount", "Transaction Amount", "Amt"],
    "type": ["Type", "Transaction Type", "TxnType"],
    "phone": ["Phone", "Sender", "Receiver", "Party"],
    "ref": ["Reference", "TransID", "Ref No"],
    "desc": ["Details", "Description", "Narration"],
}


def resolve_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    return None


def parse_momo_csv(file_bytes: bytes) -> list[Transaction]:
    df = pd.read_csv(BytesIO(file_bytes))
    df.columns = df.columns.str.strip()

    date_col = resolve_column(df, COLUMN_MAP["date"])
    amount_col = resolve_column(df, COLUMN_MAP["amount"])
    type_col = resolve_column(df, COLUMN_MAP["type"])
    phone_col = resolve_column(df, COLUMN_MAP["phone"])
    ref_col = resolve_column(df, COLUMN_MAP["ref"])
    desc_col = resolve_column(df, COLUMN_MAP["desc"])

    if not date_col or not amount_col:
        raise ValueError(
            f"Required columns not found. Need date ({COLUMN_MAP['date']}) "
            f"and amount ({COLUMN_MAP['amount']}). Found: {list(df.columns)}"
        )

    transactions = []
    for _, row in df.iterrows():
        if not pd.notna(row[date_col]) or not pd.notna(row[amount_col]):
            continue

        raw_type = str(row[type_col]).lower() if type_col and pd.notna(row[type_col]) else ""
        if any(kw in raw_type for kw in ("credit", "received", "incoming")):
            txn_type = TransactionType.INCOMING
        elif any(kw in raw_type for kw in ("debit", "sent", "outgoing")):
            txn_type = TransactionType.OUTGOING
        else:
            txn_type = TransactionType.UNKNOWN

        transactions.append(Transaction(
            id=str(uuid.uuid4()),
            date=parse_date(row[date_col]),
            amount=clean_amount(row[amount_col]),
            transaction_type=txn_type,
            phone_number=clean_phone(row[phone_col]) if phone_col and pd.notna(row.get(phone_col)) else None,
            reference=str(row[ref_col]) if ref_col and pd.notna(row.get(ref_col)) else None,
            description=str(row[desc_col]) if desc_col and pd.notna(row.get(desc_col)) else None,
            source="momo",
        ))

    return transactions
