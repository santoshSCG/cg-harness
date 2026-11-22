"""Synthetic medallion transform used to test cg-harness workflows."""

from __future__ import annotations

from typing import Any


def raw_to_silver(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate by order_id and normalize numeric amounts."""
    seen: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    for row in rows:
        oid = str(row.get("order_id", "")).strip()
        if not oid or oid in seen:
            continue
        seen.add(oid)
        gross = float(row.get("gross_amount") or 0.0)
        discount = float(row.get("discount_amount") or 0.0)
        cleaned.append(
            {
                "order_id": oid,
                "region": str(row.get("region") or "UNKNOWN").upper(),
                "gross_amount": gross,
                "discount_amount": discount,
                # Seeded bug for SAND-001: adds discount instead of subtracting it.
                "net_amount": round(gross + discount, 2),
            }
        )
    return cleaned


def silver_to_gold_summary(silver_rows: list[dict[str, Any]]) -> dict[str, float]:
    """Aggregate net_amount by region."""
    totals: dict[str, float] = {}
    for row in silver_rows:
        reg = row["region"]
        totals[reg] = round(totals.get(reg, 0.0) + float(row["net_amount"]), 2)
    return totals
