import json
import pytest
from app.parsers.momo_csv import parse_momo_csv
from app.parsers.sales import parse_sales_file
from app.parsers.momo_sms import parse_momo_sms
from app.parsers.momo_manual import parse_momo_manual
from app.models.transaction import TransactionType


class TestMomoCsvParser:
    def test_parses_mtn_format(self, mtn_momo_bytes):
        txns = parse_momo_csv(mtn_momo_bytes)
        assert len(txns) == 20

    def test_all_tagged_momo_source(self, mtn_momo_bytes):
        txns = parse_momo_csv(mtn_momo_bytes)
        assert all(t.source == "momo" for t in txns)

    def test_credit_is_incoming(self, mtn_momo_bytes):
        txns = parse_momo_csv(mtn_momo_bytes)
        credits = [t for t in txns if t.transaction_type == TransactionType.INCOMING]
        assert len(credits) == 18  # 20 rows minus 2 DEBIT

    def test_debit_is_outgoing(self, mtn_momo_bytes):
        txns = parse_momo_csv(mtn_momo_bytes)
        debits = [t for t in txns if t.transaction_type == TransactionType.OUTGOING]
        assert len(debits) == 2

    def test_parses_telecel_format(self, telecel_momo_bytes):
        txns = parse_momo_csv(telecel_momo_bytes)
        assert len(txns) == 5

    def test_telecel_ghs_prefix_cleaned(self, telecel_momo_bytes):
        txns = parse_momo_csv(telecel_momo_bytes)
        assert txns[0].amount == 100.00

    def test_telecel_phone_normalized(self, telecel_momo_bytes):
        txns = parse_momo_csv(telecel_momo_bytes)
        assert txns[0].phone_number == "0241234567"

    def test_missing_columns_raises(self):
        bad_csv = b"Name,Value\nAlice,100"
        with pytest.raises(ValueError, match="Required columns not found"):
            parse_momo_csv(bad_csv)


class TestSalesParser:
    def test_parses_csv(self, sales_csv_bytes):
        txns = parse_sales_file(sales_csv_bytes, "sales.csv")
        assert len(txns) == 20

    def test_all_tagged_sales_source(self, sales_csv_bytes):
        txns = parse_sales_file(sales_csv_bytes, "sales.csv")
        assert all(t.source == "sales" for t in txns)

    def test_all_incoming(self, sales_csv_bytes):
        txns = parse_sales_file(sales_csv_bytes, "sales.csv")
        assert all(t.transaction_type == TransactionType.INCOMING for t in txns)

    def test_amounts_parsed(self, sales_csv_bytes):
        txns = parse_sales_file(sales_csv_bytes, "sales.csv")
        assert txns[0].amount == 100.00

    def test_missing_columns_raises(self):
        bad_csv = b"Name,Value\nAlice,100"
        with pytest.raises(ValueError, match="Required columns not found"):
            parse_sales_file(bad_csv, "bad.csv")


class TestSmsParser:
    def test_parses_xml(self, sms_xml_bytes):
        txns = parse_momo_sms(sms_xml_bytes)
        assert len(txns) == 5  # 4 received + 1 sent, skips non-MoMo

    def test_received_is_incoming(self, sms_xml_bytes):
        txns = parse_momo_sms(sms_xml_bytes)
        incoming = [t for t in txns if t.transaction_type == TransactionType.INCOMING]
        assert len(incoming) == 4

    def test_sent_is_outgoing(self, sms_xml_bytes):
        txns = parse_momo_sms(sms_xml_bytes)
        outgoing = [t for t in txns if t.transaction_type == TransactionType.OUTGOING]
        assert len(outgoing) == 1

    def test_amounts_extracted(self, sms_xml_bytes):
        txns = parse_momo_sms(sms_xml_bytes)
        amounts = sorted([t.amount for t in txns])
        assert amounts == [100.0, 150.0, 200.0, 300.0, 450.0]

    def test_source_is_momo(self, sms_xml_bytes):
        txns = parse_momo_sms(sms_xml_bytes)
        assert all(t.source == "momo" for t in txns)


class TestManualParser:
    def test_parse_array(self):
        data = json.dumps([
            {"date": "2026-02-27", "amount": 100.0},
            {"date": "2026-02-26", "amount": 200.0, "phone_number": "0241234567"},
        ])
        txns = parse_momo_manual(data)
        assert len(txns) == 2
        assert txns[0].amount == 100.0
        assert txns[1].phone_number == "0241234567"

    def test_parse_single_object(self):
        data = json.dumps({"date": "2026-02-27", "amount": 50.0})
        txns = parse_momo_manual(data)
        assert len(txns) == 1

    def test_source_is_momo(self):
        data = json.dumps([{"date": "2026-02-27", "amount": 100.0}])
        txns = parse_momo_manual(data)
        assert txns[0].source == "momo"

    def test_default_type_is_incoming(self):
        data = json.dumps([{"date": "2026-02-27", "amount": 100.0}])
        txns = parse_momo_manual(data)
        assert txns[0].transaction_type == TransactionType.INCOMING

    def test_invalid_json_raises(self):
        with pytest.raises(json.JSONDecodeError):
            parse_momo_manual("not json")
