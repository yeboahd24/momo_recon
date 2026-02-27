from pydantic import BaseModel
from datetime import date
from typing import Optional


class PeriodRange(BaseModel):
    start: Optional[date] = None
    end: Optional[date] = None


class ReconciliationSummary(BaseModel):
    total_momo_incoming: float
    total_sales: float
    matched_count: int
    matched_amount: float
    unmatched_momo_count: int
    unmatched_momo_amount: float
    unmatched_sales_count: int
    unmatched_sales_amount: float
    needs_review_count: int
    needs_review_amount: float
    match_rate_percent: float
    period: PeriodRange
