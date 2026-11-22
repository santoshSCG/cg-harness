"""Unit tests for the synthetic sandbox transform."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from transform import raw_to_silver, silver_to_gold_summary


def test_deduplication_and_region_normalization():
    raw = [
        {"order_id": "O-1", "region": "eu", "gross_amount": 100.0, "discount_amount": 0.0},
        {"order_id": "O-1", "region": "eu", "gross_amount": 100.0, "discount_amount": 0.0},
        {"order_id": "O-2", "region": "us", "gross_amount": 50.0, "discount_amount": 0.0},
    ]
    silver = raw_to_silver(raw)
    assert len(silver) == 2
    assert silver[0]["region"] == "EU"
    assert silver_to_gold_summary(silver) == {"EU": 100.0, "US": 50.0}
