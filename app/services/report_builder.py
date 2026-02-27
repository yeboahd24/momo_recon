from io import BytesIO

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.models.report import PeriodRange, ReconciliationSummary
from app.models.transaction import Transaction, TransactionType
from app.services.reconciler import ReconcileResult

COLORS = {
    "matched": "C6EFCE",
    "fuzzy": "FFEB9C",
    "unmatched": "FFC7CE",
    "header": "2E75B6",
}

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color=COLORS["header"], end_color=COLORS["header"], fill_type="solid")
MATCHED_FILL = PatternFill(start_color=COLORS["matched"], end_color=COLORS["matched"], fill_type="solid")
FUZZY_FILL = PatternFill(start_color=COLORS["fuzzy"], end_color=COLORS["fuzzy"], fill_type="solid")
UNMATCHED_FILL = PatternFill(start_color=COLORS["unmatched"], end_color=COLORS["unmatched"], fill_type="solid")


def _auto_width(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 2, 40)


def _write_header(ws, headers: list[str], row: int = 1):
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")


def compute_summary(
    result: ReconcileResult,
    momo_txns: list[Transaction],
    sales_txns: list[Transaction],
) -> ReconciliationSummary:
    incoming_momo = [t for t in momo_txns if t.transaction_type == TransactionType.INCOMING]
    total_momo_incoming = sum(t.amount for t in incoming_momo)
    total_sales = sum(t.amount for t in sales_txns)

    matched_amount = sum(sale.amount for _, sale in result.matched)
    needs_review_amount = sum(sale.amount for _, sale in result.fuzzy_matched)
    unmatched_momo_amount = sum(t.amount for t in result.unmatched_momo)
    unmatched_sales_amount = sum(t.amount for t in result.unmatched_sales)

    all_dates = [t.date for t in incoming_momo] + [t.date for t in sales_txns]
    period = PeriodRange(
        start=min(all_dates) if all_dates else None,
        end=max(all_dates) if all_dates else None,
    )

    match_rate = (
        (len(result.matched) / len(sales_txns) * 100) if sales_txns else 0.0
    )

    return ReconciliationSummary(
        total_momo_incoming=total_momo_incoming,
        total_sales=total_sales,
        matched_count=len(result.matched),
        matched_amount=matched_amount,
        unmatched_momo_count=len(result.unmatched_momo),
        unmatched_momo_amount=unmatched_momo_amount,
        unmatched_sales_count=len(result.unmatched_sales),
        unmatched_sales_amount=unmatched_sales_amount,
        needs_review_count=len(result.fuzzy_matched),
        needs_review_amount=needs_review_amount,
        match_rate_percent=round(match_rate, 1),
        period=period,
    )


def _build_summary_sheet(ws, summary: ReconciliationSummary):
    ws.title = "Summary"
    rows = [
        ("Total MoMo Incoming (GHS)", summary.total_momo_incoming),
        ("Total Sales Recorded (GHS)", summary.total_sales),
        ("", ""),
        ("Matched Count", summary.matched_count),
        ("Matched Amount (GHS)", summary.matched_amount),
        ("Match Rate (%)", summary.match_rate_percent),
        ("", ""),
        ("Unmatched MoMo (no sale recorded)", summary.unmatched_momo_count),
        ("Unmatched MoMo Amount (GHS)", summary.unmatched_momo_amount),
        ("Unmatched Sales (no MoMo payment)", summary.unmatched_sales_count),
        ("Unmatched Sales Amount (GHS)", summary.unmatched_sales_amount),
        ("", ""),
        ("Needs Manual Review", summary.needs_review_count),
        ("Needs Review Amount (GHS)", summary.needs_review_amount),
        ("", ""),
        ("Period From", str(summary.period.start) if summary.period.start else "N/A"),
        ("Period To", str(summary.period.end) if summary.period.end else "N/A"),
    ]
    _write_header(ws, ["Metric", "Value"])
    for row_idx, (label, value) in enumerate(rows, 2):
        ws.cell(row=row_idx, column=1, value=label)
        ws.cell(row=row_idx, column=2, value=value)
    _auto_width(ws)


def _build_matched_sheet(ws, matched: list[tuple[Transaction, Transaction]]):
    ws.title = "Matched"
    headers = ["MoMo Date", "MoMo Amount", "Sale Date", "Sale Amount", "Customer Phone", "Status"]
    _write_header(ws, headers)
    for row_idx, (momo, sale) in enumerate(matched, 2):
        ws.cell(row=row_idx, column=1, value=str(momo.date))
        ws.cell(row=row_idx, column=2, value=momo.amount)
        ws.cell(row=row_idx, column=3, value=str(sale.date))
        ws.cell(row=row_idx, column=4, value=sale.amount)
        ws.cell(row=row_idx, column=5, value=sale.phone_number or "")
        ws.cell(row=row_idx, column=6, value="Exact Match")
        for col in range(1, 7):
            ws.cell(row=row_idx, column=col).fill = MATCHED_FILL
    _auto_width(ws)


def _build_unmatched_sheet(
    ws,
    unmatched_momo: list[Transaction],
    unmatched_sales: list[Transaction],
):
    ws.title = "Unmatched"
    # Unmatched MoMo section
    _write_header(ws, ["Date", "Amount", "Phone", "Reference", "Description", "Source"])
    row = 2
    for t in unmatched_momo:
        ws.cell(row=row, column=1, value=str(t.date))
        ws.cell(row=row, column=2, value=t.amount)
        ws.cell(row=row, column=3, value=t.phone_number or "")
        ws.cell(row=row, column=4, value=t.reference or "")
        ws.cell(row=row, column=5, value=t.description or "")
        ws.cell(row=row, column=6, value="MoMo — no matching sale")
        for col in range(1, 7):
            ws.cell(row=row, column=col).fill = UNMATCHED_FILL
        row += 1

    # Blank row separator
    row += 1

    # Unmatched Sales section
    _write_header(ws, ["Date", "Amount", "Phone", "Reference", "Description", "Source"], row)
    row += 1
    for t in unmatched_sales:
        ws.cell(row=row, column=1, value=str(t.date))
        ws.cell(row=row, column=2, value=t.amount)
        ws.cell(row=row, column=3, value=t.phone_number or "")
        ws.cell(row=row, column=4, value=t.reference or "")
        ws.cell(row=row, column=5, value=t.description or "")
        ws.cell(row=row, column=6, value="Sale — no MoMo payment")
        for col in range(1, 7):
            ws.cell(row=row, column=col).fill = UNMATCHED_FILL
        row += 1
    _auto_width(ws)


def _build_fuzzy_sheet(ws, fuzzy: list[tuple[Transaction, Transaction]]):
    ws.title = "Needs Review"
    headers = ["MoMo Date", "MoMo Amount", "Sale Date", "Sale Amount", "Customer Phone", "Reason"]
    _write_header(ws, headers)
    for row_idx, (momo, sale) in enumerate(fuzzy, 2):
        ws.cell(row=row_idx, column=1, value=str(momo.date))
        ws.cell(row=row_idx, column=2, value=momo.amount)
        ws.cell(row=row_idx, column=3, value=str(sale.date))
        ws.cell(row=row_idx, column=4, value=sale.amount)
        ws.cell(row=row_idx, column=5, value=sale.phone_number or momo.phone_number or "")
        reason = "Date mismatch (±1 day)" if momo.date != sale.date else "Duplicate amount on same day"
        ws.cell(row=row_idx, column=6, value=reason)
        for col in range(1, 7):
            ws.cell(row=row_idx, column=col).fill = FUZZY_FILL
    _auto_width(ws)


def build_report(
    result: ReconcileResult,
    momo_txns: list[Transaction],
    sales_txns: list[Transaction],
) -> BytesIO:
    wb = openpyxl.Workbook()
    summary = compute_summary(result, momo_txns, sales_txns)

    _build_summary_sheet(wb.active, summary)
    _build_matched_sheet(wb.create_sheet(), result.matched)
    _build_unmatched_sheet(wb.create_sheet(), result.unmatched_momo, result.unmatched_sales)
    _build_fuzzy_sheet(wb.create_sheet(), result.fuzzy_matched)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
