"""Price intelligence computed strictly from BuySure-observed PriceSnapshot rows."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Sequence

from app.models.product import PriceSnapshot
from app.schemas.product import PRICE_QUANT, PriceHistoryPoint, PriceSummary


def build_price_history_and_summary(
    snapshots: Sequence[PriceSnapshot],
    *,
    default_currency: str = "INR",
) -> tuple[List[PriceHistoryPoint], PriceSummary]:
    """
    Convert real DB PriceSnapshot rows into chronological history points and summary stats.

    Never invents or interpolates historical prices.
    """
    points: List[PriceHistoryPoint] = []
    values: List[Decimal] = []
    currency = default_currency

    for snap in snapshots:
        effective = snap.special_price if snap.special_price is not None else snap.selling_price
        if effective is None:
            continue
        quantized = Decimal(effective).quantize(PRICE_QUANT, rounding=ROUND_HALF_UP)
        currency = snap.currency or currency
        points.append(
            PriceHistoryPoint(
                observed_at=snap.observed_at,
                price=quantized,
                currency=currency,
                source=snap.data_source,
            )
        )
        values.append(quantized)

    if not values:
        return [], PriceSummary(
            observation_count=0,
            currency=currency,
            sufficient_history=False,
            note="No price observations have been recorded yet.",
        )

    latest_price = values[-1]
    min_price = min(values)
    max_price = max(values)
    avg_price = (sum(values) / Decimal(len(values))).quantize(PRICE_QUANT, rounding=ROUND_HALF_UP)
    sufficient = len(values) >= 2

    note = (
        f"Computed from {len(values)} BuySure observation(s)."
        if sufficient
        else "Only 1 price observation recorded so far. Check back over time to build trend history."
    )

    return points, PriceSummary(
        observation_count=len(values),
        latest_price=latest_price,
        min_price=min_price,
        max_price=max_price,
        average_price=avg_price,
        currency=currency,
        sufficient_history=sufficient,
        note=note,
    )
