import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")
client = TestClient(app)


class TestHealth:
    def test_health(self):
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestReconcileEndpoint:
    def test_csv_reconcile_returns_excel(self):
        with (
            open(os.path.join(FIXTURES_DIR, "mtn_momo_sample.csv"), "rb") as momo,
            open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales,
        ):
            resp = client.post(
                "/api/v1/reconcile",
                files={
                    "momo_file": ("momo.csv", momo, "text/csv"),
                    "sales_file": ("sales.csv", sales, "text/csv"),
                },
                data={"momo_format": "csv"},
            )
        assert resp.status_code == 200
        assert "spreadsheetml" in resp.headers["content-type"]
        assert len(resp.content) > 0

    def test_missing_sales_file_returns_422(self):
        resp = client.post(
            "/api/v1/reconcile",
            data={"momo_format": "csv"},
        )
        assert resp.status_code == 422

    def test_invalid_momo_format_returns_400(self):
        with open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales:
            resp = client.post(
                "/api/v1/reconcile",
                files={"sales_file": ("sales.csv", sales, "text/csv")},
                data={"momo_format": "invalid"},
            )
        assert resp.status_code == 400

    def test_csv_format_without_momo_file_returns_400(self):
        with open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales:
            resp = client.post(
                "/api/v1/reconcile",
                files={"sales_file": ("sales.csv", sales, "text/csv")},
                data={"momo_format": "csv"},
            )
        assert resp.status_code == 400

    def test_sms_xml_reconcile(self):
        with (
            open(os.path.join(FIXTURES_DIR, "sms_backup_sample.xml"), "rb") as momo,
            open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales,
        ):
            resp = client.post(
                "/api/v1/reconcile",
                files={
                    "momo_file": ("sms.xml", momo, "text/xml"),
                    "sales_file": ("sales.csv", sales, "text/csv"),
                },
                data={"momo_format": "sms_xml"},
            )
        assert resp.status_code == 200

    def test_manual_reconcile(self):
        import json
        manual_data = json.dumps([
            {"date": "2026-02-27", "amount": 100.0, "transaction_type": "incoming"},
        ])
        with open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales:
            resp = client.post(
                "/api/v1/reconcile",
                files={"sales_file": ("sales.csv", sales, "text/csv")},
                data={"momo_format": "manual", "momo_manual": manual_data},
            )
        assert resp.status_code == 200


class TestPreviewEndpoint:
    def test_preview_returns_json(self):
        with (
            open(os.path.join(FIXTURES_DIR, "mtn_momo_sample.csv"), "rb") as momo,
            open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales,
        ):
            resp = client.post(
                "/api/v1/preview",
                files={
                    "momo_file": ("momo.csv", momo, "text/csv"),
                    "sales_file": ("sales.csv", sales, "text/csv"),
                },
                data={"momo_format": "csv"},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert "matched_count" in data
        assert "total_momo_incoming" in data
        assert "match_rate_percent" in data
        assert data["matched_count"] >= 0

    def test_preview_summary_values(self):
        with (
            open(os.path.join(FIXTURES_DIR, "mtn_momo_sample.csv"), "rb") as momo,
            open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as sales,
        ):
            resp = client.post(
                "/api/v1/preview",
                files={
                    "momo_file": ("momo.csv", momo, "text/csv"),
                    "sales_file": ("sales.csv", sales, "text/csv"),
                },
                data={"momo_format": "csv"},
            )
        data = resp.json()
        assert data["total_momo_incoming"] > 0
        assert data["total_sales"] > 0
        assert "period" in data
