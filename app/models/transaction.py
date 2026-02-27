from pydantic import BaseModel, Field
from datetime import date
from typing import Optional
from enum import Enum


class TransactionType(str, Enum):
    INCOMING = "incoming"
    OUTGOING = "outgoing"
    UNKNOWN = "unknown"


class Transaction(BaseModel):
    id: str
    date: date
    amount: float = Field(ge=0)
    transaction_type: TransactionType
    phone_number: Optional[str] = None
    reference: Optional[str] = None
    description: Optional[str] = None
    source: str  # "momo" or "sales"
