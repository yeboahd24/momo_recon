import re
import uuid
import xml.etree.ElementTree as ET

from app.models.transaction import Transaction, TransactionType
from app.utils.normalizer import clean_phone, parse_date

RECEIVED_PATTERN = re.compile(
    r"You have received GHS\s*([\d,\.]+).*?from\s*([\d\s]+).*?on\s*([\d\/\-]+)",
    re.IGNORECASE,
)
SENT_PATTERN = re.compile(
    r"GHS\s*([\d,\.]+).*?(?:sent|transferred).*?to\s*([\d\s]+).*?on\s*([\d\/\-]+)",
    re.IGNORECASE,
)


def parse_momo_sms(file_bytes: bytes) -> list[Transaction]:
    root = ET.fromstring(file_bytes.decode("utf-8"))
    transactions = []

    for sms in root.findall("sms"):
        body = sms.get("body", "")
        if "momo" not in body.lower() and "mobile money" not in body.lower():
            continue

        match = RECEIVED_PATTERN.search(body)
        txn_type = TransactionType.INCOMING
        if not match:
            match = SENT_PATTERN.search(body)
            txn_type = TransactionType.OUTGOING
        if not match:
            continue

        amount_str, phone_str, date_str = match.groups()
        transactions.append(Transaction(
            id=str(uuid.uuid4()),
            date=parse_date(date_str.strip()),
            amount=float(amount_str.replace(",", "")),
            transaction_type=txn_type,
            phone_number=clean_phone(phone_str.strip()),
            reference=None,
            description=body[:200],
            source="momo",
        ))

    return transactions
