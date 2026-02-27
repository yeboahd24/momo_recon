import uuid
from io import BytesIO

import pandas as pd

from app.models.transaction import Transaction, TransactionType
from app.utils.normalizer import clean_amount, clean_phone, parse_date

COLUMN_MAP = {
    "date": ["date", "sale date", "transaction date", "sale_date"],
    "amount": ["amount", "sale amount", "total", "price", "sale_amount"],
    "phone": ["phone", "customer_phone", "customer phone", "mobile"],
    "desc": ["description", "item", "details", "product", "narration"],
}


def _resolve(columns: list[str], candidates: list[str]) -> str | None:
    for c in candidates:
        if c in columns:
            return c
    return None


def parse_sales_file(file_bytes: bytes, filename: str) -> list[Transaction]:
    if filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(BytesIO(file_bytes))
    else:
        df = pd.read_csv(BytesIO(file_bytes))

    df.columns = df.columns.str.strip().str.lower()

    date_col = _resolve(list(df.columns), COLUMN_MAP["date"])
    amount_col = _resolve(list(df.columns), COLUMN_MAP["amount"])
    phone_col = _resolve(list(df.columns), COLUMN_MAP["phone"])
    desc_col = _resolve(list(df.columns), COLUMN_MAP["desc"])

    if not date_col or not amount_col:
        raise ValueError(
            f"Required columns not found. Need date ({COLUMN_MAP['date']}) "
            f"and amount ({COLUMN_MAP['amount']}). Found: {list(df.columns)}"
        )

    transactions = []
    for _, row in df.iterrows():
        if not pd.notna(row[date_col]) or not pd.notna(row[amount_col]):
            continue

        transactions.append(Transaction(
            id=str(uuid.uuid4()),
            date=parse_date(row[date_col]),
            amount=clean_amount(row[amount_col]),
            transaction_type=TransactionType.INCOMING,
            phone_number=clean_phone(row[phone_col]) if phone_col and pd.notna(row.get(phone_col)) else None,
            reference=None,
            description=str(row[desc_col]) if desc_col and pd.notna(row.get(desc_col)) else None,
            source="sales",
        ))

    return transactions
