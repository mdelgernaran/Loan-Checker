"""Convert the existing DOCX extractor output to the calculator input schema."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from backend.calculator import calculate_interest
from backend.models import InterestRate, LoanInput


def to_loan_input(extracted: dict[str, Any]) -> LoanInput:
    relative = extracted.get("relative_daily_loan")
    if relative:
        return _relative_daily_input(extracted, relative)

    rows = extracted["repayment_schedule"]
    principal = extracted["principal_baht"]
    end = extracted["contract_end_date"]
    scheduled_principal = sum(Decimal(str(row["principal_baht"])) for row in rows)
    rounding_tolerance = Decimal("0.005") * len(rows)
    schedule_complete = bool(
        rows and end and principal is not None
        and [row["number"] for row in rows] == list(range(1, len(rows) + 1))
        and all(row["due_date"] and row["payment_baht"] > 0 for row in rows)
        and rows[-1]["due_date"] == end
        and abs(scheduled_principal - Decimal(str(principal))) <= rounding_tolerance
    )
    quoted = next(term for term in extracted["interest_terms"] if term["kind"] == "quoted")
    basis = quoted["calculation_method"] or ""
    upfront = extracted["fees"]["upfront_deductions_baht"]

    return LoanInput.model_validate({
        "lender": extracted["lender"],
        "contract": {
            "reference": extracted["loan_reference"],
            "money_received_date": extracted["date_money_arrives"],
            "end_date": end,
        },
        "loan": {
            "gross_amount_baht": principal,
            "net_amount_received_baht": extracted["amount_received_baht"],
        },
        "interest_rates": [{
            "rate_percent": quoted["rate_percent"],
            "period": "yearly" if quoted["rate_period"] == "annual" else None,
            "basis": "outstanding_balance" if "reducing balance" in basis.lower() else None,
            "source_text": quoted["calculation_method"],
        }] if quoted["rate_percent"] is not None else [],
        "fees": [{"amount_baht": upfront, "timing": "deducted_upfront", "applies": True}] if upfront else [],
        "repayment_schedule": {
            "complete": schedule_complete,
            "payments": [{"date": row["due_date"], "amount_baht": row["payment_baht"]} for row in rows],
        } if rows else None,
    })


def _relative_daily_input(extracted: dict[str, Any], relative: dict[str, Any]) -> LoanInput:
    # Anchor relative dates for the calculator's elapsed-day math only.
    start = date(2000, 1, 1)
    end = start + timedelta(days=relative["days"])
    principal = Decimal(str(extracted["amount_received_baht"]))
    rate = InterestRate(
        rate_percent=Decimal(relative["charge_baht"]) / Decimal(relative["per_principal_baht"]) * 100,
        period="daily",
        method="simple",
        basis="gross_principal",
    )
    repayment = principal + calculate_interest(rate, principal, start, end)
    return LoanInput.model_validate({
        "lender": extracted["lender"],
        "contract": {"money_received_date": start, "end_date": end},
        "loan": {"gross_amount_baht": principal, "net_amount_received_baht": principal},
        "interest_rates": [rate],
        "repayment_schedule": {
            "complete": True,
            "payments": [{"date": end, "amount_baht": repayment}],
        },
        "extraction_warnings": [
            "The calculation assumes on-time payment. Conditional late charges are excluded.",
        ],
    })
