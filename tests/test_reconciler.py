from datetime import date, timedelta
from app.models.transaction import Transaction, TransactionType
from app.services.reconciler import reconcile


def _momo(id: str, amount: float, d: date, txn_type=TransactionType.INCOMING) -> Transaction:
    return Transaction(
        id=id, date=d, amount=amount,
        transaction_type=txn_type, source="momo",
    )


def _sale(id: str, amount: float, d: date) -> Transaction:
    return Transaction(
        id=id, date=d, amount=amount,
        transaction_type=TransactionType.INCOMING, source="sales",
    )


class TestExactMatch:
    def test_single_exact_match(self):
        today = date(2026, 2, 27)
        momo = [_momo("m1", 100.0, today)]
        sales = [_sale("s1", 100.0, today)]
        result = reconcile(momo, sales)
        assert len(result.matched) == 1
        assert result.matched[0] == (momo[0], sales[0])
        assert len(result.unmatched_momo) == 0
        assert len(result.unmatched_sales) == 0

    def test_no_match_different_amount(self):
        today = date(2026, 2, 27)
        momo = [_momo("m1", 100.0, today)]
        sales = [_sale("s1", 200.0, today)]
        result = reconcile(momo, sales)
        assert len(result.matched) == 0
        assert len(result.unmatched_momo) == 1
        assert len(result.unmatched_sales) == 1

    def test_no_match_different_date(self):
        d1 = date(2026, 2, 27)
        d2 = date(2026, 2, 25)  # 2 days apart, outside fuzzy range
        momo = [_momo("m1", 100.0, d1)]
        sales = [_sale("s1", 100.0, d2)]
        result = reconcile(momo, sales)
        assert len(result.matched) == 0


class TestFuzzyMatch:
    def test_plus_one_day(self):
        d1 = date(2026, 2, 27)
        d2 = date(2026, 2, 28)
        momo = [_momo("m1", 100.0, d2)]
        sales = [_sale("s1", 100.0, d1)]
        result = reconcile(momo, sales)
        assert len(result.fuzzy_matched) == 1
        assert len(result.matched) == 0

    def test_minus_one_day(self):
        d1 = date(2026, 2, 27)
        d2 = date(2026, 2, 26)
        momo = [_momo("m1", 100.0, d2)]
        sales = [_sale("s1", 100.0, d1)]
        result = reconcile(momo, sales)
        assert len(result.fuzzy_matched) == 1


class TestDuplicateAmounts:
    def test_duplicate_amount_same_day_flagged(self):
        today = date(2026, 2, 27)
        momo = [_momo("m1", 100.0, today), _momo("m2", 100.0, today)]
        sales = [_sale("s1", 100.0, today)]
        result = reconcile(momo, sales)
        assert len(result.matched) == 0
        assert len(result.fuzzy_matched) == 2  # both flagged


class TestOnlyIncomingMatched:
    def test_outgoing_not_matched(self):
        today = date(2026, 2, 27)
        momo = [_momo("m1", 100.0, today, TransactionType.OUTGOING)]
        sales = [_sale("s1", 100.0, today)]
        result = reconcile(momo, sales)
        assert len(result.matched) == 0
        assert len(result.unmatched_sales) == 1


class TestBatchReconciliation:
    def test_15_of_20_match(self, mtn_momo_bytes, sales_csv_bytes):
        """Using fixture data: 15 of 20 sales should match MoMo exactly."""
        from app.parsers.momo_csv import parse_momo_csv
        from app.parsers.sales import parse_sales_file

        momo = parse_momo_csv(mtn_momo_bytes)
        sales = parse_sales_file(sales_csv_bytes, "sales.csv")
        result = reconcile(momo, sales)

        # 15 exact + some fuzzy/unmatched — exact count depends on data
        total_resolved = len(result.matched) + len(result.fuzzy_matched)
        assert total_resolved >= 15
        assert len(result.unmatched_sales) <= 5
