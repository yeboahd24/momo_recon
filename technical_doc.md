# MoMo Reconciliation Tool for Small Businesses
### Technical Design Document v1.0

---

## 1. Project Overview

A stateless FastAPI service that accepts MoMo transaction data (CSV, SMS log, or manual entry) and a sales record (CSV/Excel), reconciles them, and returns a downloadable Excel report with matched transactions and a summary. No user accounts. No persistent storage. Files are processed in memory and discarded immediately.

**Design principle:** Files go in → reconciliation report comes out → server forgets everything. No user accounts. No persistent storage. Process in memory, return the report, discard all data immediately.

---

## 2. System Architecture

```
┌──────────────────────────────────────────────────────────┐
│                        Frontend                          │
│   Upload MoMo file + Sales file → View summary → Download│
└───────────────────┬──────────────────────────────────────┘
                    │ HTTPS multipart/form-data
                    ▼
┌──────────────────────────────────────────────────────────┐
│                   FastAPI Backend                        │
│                                                          │
│  ┌─────────────┐   ┌──────────────┐   ┌──────────────┐  │
│  │ MoMo Parser │   │ Sales Parser │   │  Reconciler  │  │
│  │  (CSV/SMS/  │──▶│  (CSV/XLSX)  │──▶│   Engine     │  │
│  │   manual)   │   └──────────────┘   └──────┬───────┘  │
│  └─────────────┘                             │          │
│                                              ▼          │
│                                    ┌──────────────────┐ │
│                                    │  Report Builder  │ │
│                                    │  (Excel output)  │ │
│                                    └──────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

- **Backend:** FastAPI (Python 3.11+)
- **File Processing:** pandas, openpyxl
- **SMS Parsing:** Python's built-in `xml.etree` (for SMS Backup & Restore XML format)
- **Frontend:** React or plain HTML/JS
- **Hosting:** Render (backend), Vercel (frontend)
- **Storage:** None — everything in memory (`io.BytesIO`)

---

## 3. Project Structure

```
momo-recon-api/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── routers/
│   │   └── reconcile.py          # /reconcile and /health endpoints
│   ├── models/
│   │   ├── transaction.py        # Shared internal transaction schema
│   │   └── report.py             # Report output models
│   ├── parsers/
│   │   ├── base.py               # Abstract base parser
│   │   ├── momo_csv.py           # MTN/Telecel CSV export parser
│   │   ├── momo_sms.py           # SMS Backup XML parser
│   │   ├── momo_manual.py        # JSON body for manual entry
│   │   └── sales.py              # Sales CSV/Excel parser
│   ├── services/
│   │   ├── reconciler.py         # Core matching engine
│   │   └── report_builder.py     # Excel report generator
│   └── utils/
│       └── normalizer.py         # Date/amount/phone cleaning helpers
├── tests/
│   ├── fixtures/                 # Sample CSV, XML, XLSX files
│   ├── test_parsers.py
│   ├── test_reconciler.py
│   └── test_report_builder.py
├── requirements.txt
└── README.md
```

---

## 4. The Internal Transaction Schema

This is the most critical design decision. Every parser — regardless of input format — must normalize into this single model before any processing occurs.

```python
# models/transaction.py
from pydantic import BaseModel
from datetime import date
from typing import Optional
from enum import Enum

class TransactionType(str, Enum):
    INCOMING = "incoming"   # money received
    OUTGOING = "outgoing"   # money sent / withdrawn
    UNKNOWN  = "unknown"

class Transaction(BaseModel):
    id: str                          # internal UUID assigned at parse time
    date: date                       # normalized to YYYY-MM-DD
    amount: float                    # always positive
    transaction_type: TransactionType
    phone_number: Optional[str]      # sender/receiver, cleaned to 10 digits
    reference: Optional[str]         # MoMo transaction ID if available
    description: Optional[str]       # raw description text
    source: str                      # "momo" or "sales"
```

Every parser returns `List[Transaction]`. The reconciler never knows or cares which format the data came from.

---

## 5. Input Formats & Parsers

### 5.1 MoMo CSV Parser (`parsers/momo_csv.py`)

MTN MoMo and Telecel Cash CSV exports have slightly different column names. The parser must handle both.

```python
import pandas as pd
import uuid
from datetime import date
from app.models.transaction import Transaction, TransactionType
from app.utils.normalizer import clean_phone, clean_amount, parse_date

# Known column name variants across MoMo providers
COLUMN_MAP = {
    "date":   ["Date", "Transaction Date", "TransDate"],
    "amount": ["Amount", "Transaction Amount", "Amt"],
    "type":   ["Type", "Transaction Type", "TxnType"],
    "phone":  ["Phone", "Sender", "Receiver", "Party"],
    "ref":    ["Reference", "TransID", "Ref No"],
    "desc":   ["Details", "Description", "Narration"],
}

def resolve_column(df: pd.DataFrame, candidates: list) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    return None

def parse_momo_csv(file_bytes: bytes) -> list[Transaction]:
    df = pd.read_csv(pd.io.common.BytesIO(file_bytes))
    df.columns = df.columns.str.strip()
    transactions = []

    for _, row in df.iterrows():
        date_col   = resolve_column(df, COLUMN_MAP["date"])
        amount_col = resolve_column(df, COLUMN_MAP["amount"])
        type_col   = resolve_column(df, COLUMN_MAP["type"])
        phone_col  = resolve_column(df, COLUMN_MAP["phone"])
        ref_col    = resolve_column(df, COLUMN_MAP["ref"])
        desc_col   = resolve_column(df, COLUMN_MAP["desc"])

        raw_type = str(row[type_col]).lower() if type_col else ""
        if "credit" in raw_type or "received" in raw_type or "incoming" in raw_type:
            txn_type = TransactionType.INCOMING
        elif "debit" in raw_type or "sent" in raw_type or "outgoing" in raw_type:
            txn_type = TransactionType.OUTGOING
        else:
            txn_type = TransactionType.UNKNOWN

        transactions.append(Transaction(
            id=str(uuid.uuid4()),
            date=parse_date(row[date_col]) if date_col else date.today(),
            amount=clean_amount(row[amount_col]) if amount_col else 0.0,
            transaction_type=txn_type,
            phone_number=clean_phone(row[phone_col]) if phone_col else None,
            reference=str(row[ref_col]) if ref_col else None,
            description=str(row[desc_col]) if desc_col else None,
            source="momo"
        ))
    return transactions
```

### 5.2 SMS XML Parser (`parsers/momo_sms.py`)

Uses the "SMS Backup & Restore" Android app format — the most common way users export SMS logs.

```python
import xml.etree.ElementTree as ET
import re, uuid
from app.models.transaction import Transaction, TransactionType
from app.utils.normalizer import clean_phone, parse_date

# MoMo SMS patterns (covers MTN and Telecel formats)
RECEIVED_PATTERN = re.compile(
    r"You have received GHS\s*([\d,\.]+).*?from\s*([\d\s]+).*?on\s*([\d\/\-]+)",
    re.IGNORECASE
)
SENT_PATTERN = re.compile(
    r"GHS\s*([\d,\.]+).*?(?:sent|transferred).*?to\s*([\d\s]+).*?on\s*([\d\/\-]+)",
    re.IGNORECASE
)

def parse_momo_sms(file_bytes: bytes) -> list[Transaction]:
    root = ET.fromstring(file_bytes.decode("utf-8"))
    transactions = []

    for sms in root.findall("sms"):
        body = sms.get("body", "")
        # Only process MoMo messages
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
            source="momo"
        ))
    return transactions
```

### 5.3 Manual Entry (`parsers/momo_manual.py`)

User submits a JSON array directly — useful for small businesses that want to enter a few transactions without exporting anything.

```python
# Request body for manual entry
class ManualTransaction(BaseModel):
    date: date
    amount: float = Field(gt=0)
    transaction_type: TransactionType
    phone_number: Optional[str] = None
    description: Optional[str] = None
```

### 5.4 Sales File Parser (`parsers/sales.py`)

Handles both CSV and Excel. Required columns: `date`, `amount`. Optional: `customer_phone`, `description`.

```python
def parse_sales_file(file_bytes: bytes, filename: str) -> list[Transaction]:
    if filename.endswith(".xlsx") or filename.endswith(".xls"):
        df = pd.read_excel(pd.io.common.BytesIO(file_bytes))
    else:
        df = pd.read_csv(pd.io.common.BytesIO(file_bytes))

    df.columns = df.columns.str.strip().str.lower()
    # ... normalize and return List[Transaction] with source="sales"
```

---

## 6. Reconciliation Engine (`services/reconciler.py`)

### Matching Logic

Primary match: **amount + same date**
Fallback: **amount + ±1 day** (flagged as "fuzzy match" in report)
Duplicate guard: if two MoMo transactions share the same amount and date, flag both for manual review.

```python
from collections import defaultdict
from app.models.transaction import Transaction

class ReconcileResult:
    matched: list[tuple[Transaction, Transaction]]      # (momo, sale)
    fuzzy_matched: list[tuple[Transaction, Transaction]] # flagged for review
    unmatched_momo: list[Transaction]
    unmatched_sales: list[Transaction]

def reconcile(momo_txns: list[Transaction],
              sales_txns: list[Transaction]) -> ReconcileResult:

    result = ReconcileResult()
    used_momo = set()
    used_sales = set()

    # Index MoMo incoming transactions by (amount, date)
    momo_index = defaultdict(list)
    for t in momo_txns:
        if t.transaction_type == "incoming":
            momo_index[(t.amount, t.date)].append(t)

    for sale in sales_txns:
        key = (sale.amount, sale.date)
        candidates = momo_index.get(key, [])
        # Remove already-used transactions
        candidates = [c for c in candidates if c.id not in used_momo]

        if len(candidates) == 1:
            match = candidates[0]
            result.matched.append((match, sale))
            used_momo.add(match.id)
            used_sales.add(sale.id)
        elif len(candidates) > 1:
            # Duplicate amount on same day — flag all for review
            for c in candidates:
                result.fuzzy_matched.append((c, sale))
        else:
            # Try ±1 day fuzzy match
            from datetime import timedelta
            for delta in [-1, 1]:
                fuzzy_key = (sale.amount,
                             sale.date + timedelta(days=delta))
                fuzzy_candidates = [
                    c for c in momo_index.get(fuzzy_key, [])
                    if c.id not in used_momo
                ]
                if fuzzy_candidates:
                    result.fuzzy_matched.append(
                        (fuzzy_candidates[0], sale)
                    )
                    used_momo.add(fuzzy_candidates[0].id)
                    used_sales.add(sale.id)
                    break

    result.unmatched_momo = [
        t for t in momo_txns
        if t.id not in used_momo and t.transaction_type == "incoming"
    ]
    result.unmatched_sales = [
        t for t in sales_txns if t.id not in used_sales
    ]
    return result
```

---

## 7. Report Builder (`services/report_builder.py`)

Returns an `io.BytesIO` Excel file with multiple sheets. Never written to disk.

```python
import openpyxl
from openpyxl.styles import PatternFill, Font
from io import BytesIO

COLORS = {
    "matched":       "C6EFCE",  # green
    "fuzzy":         "FFEB9C",  # yellow
    "unmatched":     "FFC7CE",  # red
    "header":        "2E75B6",  # blue
}

def build_report(result: ReconcileResult,
                 momo_txns: list,
                 sales_txns: list) -> BytesIO:
    wb = openpyxl.Workbook()

    _build_summary_sheet(wb, result, momo_txns, sales_txns)
    _build_matched_sheet(wb, result.matched)
    _build_unmatched_sheet(wb, result.unmatched_momo, result.unmatched_sales)
    _build_fuzzy_sheet(wb, result.fuzzy_matched)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
```

**Sheet 1 — Summary** *(the "one page answer" for the business owner)*
- Total MoMo incoming received (GHS)
- Total sales recorded (GHS)
- Amount matched (GHS + count)
- Amount unmatched on MoMo side (mystery money — no sale recorded)
- Amount unmatched on sales side (unpaid sales — chase these)
- Needs manual review (duplicate amounts on same day)
- Match rate (%)
- Period covered (date range auto-detected from data)

**Sheet 2 — Matched Transactions** (green rows)
MoMo Date | MoMo Amount | Sale Date | Sale Amount | Customer Phone | Status

**Sheet 3 — Unmatched**
Split into two tables: MoMo transactions with no matching sale, and sales with no matching MoMo payment.

**Sheet 4 — Needs Review** (yellow rows)
Fuzzy matches and duplicate-amount transactions for the user to confirm manually.

---

## 8. API Design

### Base URL
```
https://your-api.onrender.com/api/v1
```

### `POST /reconcile`

Accepts `multipart/form-data`:

| Field | Type | Required | Description |
|---|---|---|---|
| `momo_file` | file | No* | CSV or SMS XML |
| `momo_manual` | JSON string | No* | Manual transactions array |
| `sales_file` | file | Yes | CSV or XLSX |
| `momo_format` | string | Yes | `"csv"`, `"sms_xml"`, `"manual"` |

*Either `momo_file` or `momo_manual` required.

**Response:** `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
Returns the Excel report as a direct file download.

### `POST /preview`

Same input as `/reconcile` but returns a JSON summary instead of a file download. Used by the frontend to show a quick summary before the user downloads the full report.

```json
{
  "total_momo_incoming": 8450.00,
  "total_sales": 9200.00,
  "matched_count": 14,
  "matched_amount": 7800.00,
  "unmatched_momo_count": 2,
  "unmatched_sales_count": 3,
  "needs_review_count": 1,
  "match_rate_percent": 84.8,
  "period": {
    "from": "2026-02-01",
    "to": "2026-02-27"
  }
}
```

### `GET /health`
Standard health check.

---

## 9. Normalizer Utilities (`utils/normalizer.py`)

These are critical — real-world MoMo data is messy.

```python
import re
from datetime import date
from dateutil import parser as dateparser

def clean_amount(raw) -> float:
    """Handles: '1,200.00', 'GHS 450', '450.0', '1200'"""
    cleaned = re.sub(r"[^\d\.]", "", str(raw))
    return float(cleaned) if cleaned else 0.0

def clean_phone(raw: str) -> str:
    """Normalize to 10-digit format: 0241234567"""
    digits = re.sub(r"\D", "", str(raw))
    if digits.startswith("233") and len(digits) == 12:
        digits = "0" + digits[3:]
    return digits[-10:] if len(digits) >= 10 else digits

def parse_date(raw: str) -> date:
    """Handles: '27/02/2026', '2026-02-27', 'Feb 27 2026', etc."""
    try:
        return dateparser.parse(str(raw), dayfirst=True).date()
    except Exception:
        return date.today()
```

---

## 10. Tech Stack & Dependencies

```
# requirements.txt
fastapi>=0.111.0
uvicorn[standard]>=0.30.0
python-multipart>=0.0.9      # file uploads
pandas>=2.2.0
openpyxl>=3.1.0              # Excel read/write
python-dateutil>=2.9.0       # flexible date parsing
pydantic>=2.7.0
```

---

## 11. Testing Strategy

```
tests/fixtures/
├── mtn_momo_sample.csv        # real-format MTN export with 20 rows
├── telecel_momo_sample.csv    # Telecel variant
├── sms_backup_sample.xml      # SMS Backup & Restore format
└── sales_sample.xlsx          # 20 sales entries, 15 matching MoMo
```

Key test cases:
- Parser correctly normalizes dates in 3 different formats
- Parser handles missing optional columns without crashing
- Reconciler matches 15/20 when 15 exact matches exist
- Reconciler flags duplicate amounts on same day
- Reconciler catches ±1 day fuzzy match correctly
- Report builder returns valid `.xlsx` bytes
- `/reconcile` endpoint returns a downloadable file with correct content-type

---

## 12. Deployment

| Component | Platform | Cost |
|---|---|---|
| FastAPI backend | Render (free tier) | Free |
| Frontend | Vercel | Free |
| File storage | None needed | — |

Render start command:
```
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Set max upload size in FastAPI to avoid abuse:
```python
from fastapi import UploadFile
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
```

---

## 13. MVP Build Order

1. **Normalizer utilities** — `clean_amount`, `clean_phone`, `parse_date`
2. **Transaction model** — the shared schema everything depends on
3. **MoMo CSV parser** — most common input, test against real MTN export
4. **Sales CSV parser** — simple, get it working fast
5. **Reconciler engine** — exact match first, add fuzzy in same pass
6. **Report builder** — Excel output with color-coded sheets
7. **FastAPI endpoints** — wire everything together
8. **SMS XML parser** — add after core flow is stable
9. **Frontend** — drag-and-drop upload, preview summary, download button

---

## 14. Future Enhancements (Post-MVP)

- Support Telecel Cash SMS format (different regex patterns)
- WhatsApp-based submission (user forwards MoMo SMS to a bot)
- PDF report option alongside Excel
- Category tagging (mark transactions as rent, stock, etc.)
- Weekly/monthly trend charts in the Excel summary sheet