import os
import pytest

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
def mtn_momo_bytes():
    with open(os.path.join(FIXTURES_DIR, "mtn_momo_sample.csv"), "rb") as f:
        return f.read()


@pytest.fixture
def telecel_momo_bytes():
    with open(os.path.join(FIXTURES_DIR, "telecel_momo_sample.csv"), "rb") as f:
        return f.read()


@pytest.fixture
def sales_csv_bytes():
    with open(os.path.join(FIXTURES_DIR, "sales_sample.csv"), "rb") as f:
        return f.read()


@pytest.fixture
def sms_xml_bytes():
    with open(os.path.join(FIXTURES_DIR, "sms_backup_sample.xml"), "rb") as f:
        return f.read()
