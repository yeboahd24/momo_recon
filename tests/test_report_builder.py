from datetime import date
from io import BytesIO

import openpyxl

from app.models.transaction import Transaction, TransactionType
from app.services.reconciler import ReconcileResult, reconcile
from app.services.report_builder import build_report, compute_summary


def _momo(id: str, amount: float, d: date) -> Transaction:
    return Transaction(
        id=id, date=d, amount=amount,
        transaction_type=TransactionType.INCOMING, source="momo",
    )


def _sale(id: str, amount: float, d: date) -> Transaction:
    return Transaction(
        id=id, date=d, amount=amount,
        transaction_type=TransactionType.INCOMING, source="sales",
    )


def _sample_data():
    today = date(2026, 2, 27)
    yesterday = date(2026, 2, 26)
    momo = [
        _momo("m1", 100.0, today),
        _momo("m2", 200.0, today),
        _momo("m3", 300.0, yesterday),
        _momo("m4", 400.0, yesterday),  # unmatched
    ]
    sales = [
        _sale("s1", 100.0, today),
        _sale("s2", 200.0, today),
        _sale("s3", 300.0, yesterday),
        _sale("s4", 999.0, today),  # unmatched
    ]
    return momo, sales


class TestComputeSummary:
    def test_summary_values(self):
        momo, sales = _sample_data()
        result = reconcile(momo, sales)
        summary = compute_summary(result, momo, sales)
        assert summary.matched_count == 3
        assert summary.matched_amount == 600.0  # 100+200+300
        assert summary.unmatched_momo_count == 1
        assert summary.unmatched_sales_count == 1
        assert summary.total_momo_incoming == 1000.0
        assert summary.total_sales == 1599.0
        assert summary.period.start == date(2026, 2, 26)
        assert summary.period.end == date(2026, 2, 27)


class TestBuildReport:
    def test_returns_valid_xlsx(self):
        momo, sales = _sample_data()
        result = reconcile(momo, sales)
        buf = build_report(result, momo, sales)
        assert isinstance(buf, BytesIO)
        wb = openpyxl.load_workbook(buf)
        assert wb is not None

    def test_has_four_sheets(self):
        momo, sales = _sample_data()
        result = reconcile(momo, sales)
        buf = build_report(result, momo, sales)
        wb = openpyxl.load_workbook(buf)
        assert len(wb.sheetnames) == 4
        assert wb.sheetnames == ["Summary", "Matched", "Unmatched", "Needs Review"]

    def test_matched_sheet_row_count(self):
        momo, sales = _sample_data()
        result = reconcile(momo, sales)
        buf = build_report(result, momo, sales)
        wb = openpyxl.load_workbook(buf)
        ws = wb["Matched"]
        # Header + 3 matched rows
        data_rows = [r for r in ws.iter_rows(min_row=2) if r[0].value is not None]
        assert len(data_rows) == 3

    def test_summary_sheet_has_metrics(self):
        momo, sales = _sample_data()
        result = reconcile(momo, sales)
        buf = build_report(result, momo, sales)
        wb = openpyxl.load_workbook(buf)
        ws = wb["Summary"]
        # Check first metric row
        assert ws.cell(row=2, column=1).value == "Total MoMo Incoming (GHS)"
        assert ws.cell(row=2, column=2).value == 1000.0
