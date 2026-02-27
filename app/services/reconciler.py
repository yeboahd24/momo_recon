from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from app.models.transaction import Transaction, TransactionType


@dataclass
class ReconcileResult:
    matched: list[tuple[Transaction, Transaction]] = field(default_factory=list)
    fuzzy_matched: list[tuple[Transaction, Transaction]] = field(default_factory=list)
    unmatched_momo: list[Transaction] = field(default_factory=list)
    unmatched_sales: list[Transaction] = field(default_factory=list)


def reconcile(
    momo_txns: list[Transaction],
    sales_txns: list[Transaction],
) -> ReconcileResult:
    result = ReconcileResult()
    used_momo: set[str] = set()
    used_sales: set[str] = set()

    # Index incoming MoMo transactions by (amount, date)
    momo_index: dict[tuple[float, object], list[Transaction]] = defaultdict(list)
    for t in momo_txns:
        if t.transaction_type == TransactionType.INCOMING:
            momo_index[(t.amount, t.date)].append(t)

    # Pass 1: exact match (amount + same date)
    for sale in sales_txns:
        key = (sale.amount, sale.date)
        candidates = [c for c in momo_index.get(key, []) if c.id not in used_momo]

        if len(candidates) == 1:
            match = candidates[0]
            result.matched.append((match, sale))
            used_momo.add(match.id)
            used_sales.add(sale.id)
        elif len(candidates) > 1:
            # Duplicate amount on same day — flag all for manual review
            for c in candidates:
                result.fuzzy_matched.append((c, sale))
                used_momo.add(c.id)
            used_sales.add(sale.id)

    # Pass 2: fuzzy match (amount + +/-1 day) for remaining unmatched sales
    for sale in sales_txns:
        if sale.id in used_sales:
            continue

        for delta in (-1, 1):
            fuzzy_key = (sale.amount, sale.date + timedelta(days=delta))
            fuzzy_candidates = [
                c for c in momo_index.get(fuzzy_key, [])
                if c.id not in used_momo
            ]
            if fuzzy_candidates:
                result.fuzzy_matched.append((fuzzy_candidates[0], sale))
                used_momo.add(fuzzy_candidates[0].id)
                used_sales.add(sale.id)
                break

    # Collect unmatched
    result.unmatched_momo = [
        t for t in momo_txns
        if t.id not in used_momo and t.transaction_type == TransactionType.INCOMING
    ]
    result.unmatched_sales = [
        t for t in sales_txns
        if t.id not in used_sales
    ]

    return result
