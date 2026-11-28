"""Deterministic calculations for extracted loan terms."""

from __future__ import annotations

from typing import Any


def _monthly_irr(principal: float, payments: list[float]) -> float | None:
    """Find the monthly rate whose present value equals the cash received."""
    if principal <= 0 or not payments:
        return None
    low, high = -0.99, 10.0
    for _ in range(100):
        rate = (low + high) / 2
        present_value = sum(payment / ((1 + rate) ** (index + 1)) for index, payment in enumerate(payments))
        if present_value > principal:
            low = rate
        else:
            high = rate
    return ((1 + (low + high) / 2) ** 12 - 1) * 100


def calculate_loan(extracted: dict[str, Any]) -> dict[str, Any]:
    """Add repayment cost, effective rate, and a simple verdict to extraction data."""
    payments = [row["payment_baht"] for row in extracted.get("repayment_schedule", [])]
    received = extracted.get("amount_received_baht")
    total = extracted.get("total_repayment_baht")
    effective_rate = _monthly_irr(received, payments) if received and payments else None

    result = dict(extracted)
    result["effective_annual_rate_percent"] = round(effective_rate, 2) if effective_rate is not None else None
    result["verdict"] = "amber" if result.get("total_borrowing_cost_baht") is not None else "amber"
    reasons = []
    if result.get("total_borrowing_cost_baht") is not None:
        reasons.append(
            f"Total scheduled repayment is THB {total:,.2f}; borrowing cost is "
            f"THB {result['total_borrowing_cost_baht']:,.2f}."
        )
    if result.get("penalties", {}).get("default_interest"):
        reasons.append("The contract contains a default-interest term that should be checked.")
    result["reasons"] = reasons
    result["safer_options"] = []
    return result
