import json
import uuid
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from app.models.transaction import Transaction, TransactionType
from app.utils.normalizer import clean_phone, parse_date


class ManualTransaction(BaseModel):
    date: date
    amount: float = Field(gt=0)
    transaction_type: TransactionType = TransactionType.INCOMING
    phone_number: Optional[str] = None
    description: Optional[str] = None


def parse_momo_manual(json_string: str) -> list[Transaction]:
    raw = json.loads(json_string)
    if isinstance(raw, dict):
        raw = [raw]

    entries = [ManualTransaction(**item) for item in raw]

    return [
        Transaction(
            id=str(uuid.uuid4()),
            date=entry.date,
            amount=entry.amount,
            transaction_type=entry.transaction_type,
            phone_number=clean_phone(entry.phone_number) if entry.phone_number else None,
            reference=None,
            description=entry.description,
            source="momo",
        )
        for entry in entries
    ]
