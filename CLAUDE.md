# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MoMo Reconciliation Tool — a stateless FastAPI service that accepts MoMo (mobile money) transaction data and sales records, reconciles them, and returns a downloadable Excel report. No user accounts, no persistent storage. All files processed in memory and discarded immediately.

The full technical specification is in `technical_doc.md`.

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic v2
- **File Processing:** pandas, openpyxl
- **SMS Parsing:** xml.etree (stdlib)
- **Date Parsing:** python-dateutil (dayfirst=True default for Ghanaian date formats)
- **Frontend:** TBD (React or plain HTML/JS)
- **Deployment:** Render (backend), Vercel (frontend)

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Run all tests
pytest

# Run a single test file
pytest tests/test_parsers.py

# Run a specific test
pytest tests/test_reconciler.py::test_exact_match -v
```

## Architecture

The processing pipeline is strictly linear and stateless:

```
Input files → Parsers → [Transaction] → Reconciler → ReconcileResult → Report Builder → Excel (BytesIO)
```

### Critical Abstraction: Transaction Model

Every parser normalizes its input into `List[Transaction]` (defined in `app/models/transaction.py`). The reconciler and report builder never know which input format produced the data. This is the central design decision — all new parsers must output this same model.

### Key Modules

- **`app/parsers/`** — Format-specific parsers (MoMo CSV, SMS XML, manual JSON, sales CSV/XLSX). Each returns `List[Transaction]`.
- **`app/services/reconciler.py`** — Matching engine. Primary: amount + same date. Fallback: amount ± 1 day (fuzzy). Flags duplicate amounts on same day for manual review.
- **`app/services/report_builder.py`** — Generates multi-sheet Excel workbook in memory. Sheets: Summary, Matched (green), Unmatched (red), Needs Review (yellow).
- **`app/utils/normalizer.py`** — `clean_amount()`, `clean_phone()`, `parse_date()`. Critical for handling messy real-world MoMo data (GHS prefixes, +233 phone numbers, mixed date formats).
- **`app/routers/reconcile.py`** — Three endpoints: `POST /api/v1/reconcile` (Excel download), `POST /api/v1/preview` (JSON summary), `GET /api/v1/health`.

### Data Flow Details

- MoMo parsers tag transactions with `source="momo"`, sales parser uses `source="sales"`
- Reconciler only matches MoMo transactions with `transaction_type="incoming"` against sales
- Phone numbers normalize to 10-digit Ghanaian format (e.g., 0241234567)
- Amounts are always stored as positive floats
- Max upload size: 5MB

## MVP Build Order

Follow this sequence — each step depends on the previous:

1. Normalizer utilities → 2. Transaction model → 3. MoMo CSV parser → 4. Sales CSV parser → 5. Reconciler engine → 6. Report builder → 7. FastAPI endpoints → 8. SMS XML parser → 9. Frontend
