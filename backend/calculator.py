"""Deterministic loan cost calculations using the structured extraction models.

The calculator deliberately returns unknown amounts as ``None`` when contract
terms cannot support a defensible calculation. It does not apply legal limits;
verdict remains ``None`` until a separate, configured rules engine assesses it.
All monetary and rate arithmetic uses :class:`~decimal.Decimal`.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from typing import Iterable

try:  # Support both ``import backend.calculator`` and imports from backend/.
    from .models import (
        Fee,
        InterestRate,
        LoanCalculationResult,
        LoanInput,
        Penalty,
        Repayment,
    )
except ImportError:  # pragma: no cover - exercised by the eventual FastAPI layout
    from models import Fee, InterestRate, LoanCalculationResult, LoanInput, Penalty, Repayment


ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")
YEAR_DAYS = Decimal("365")
CENT = Decimal("0.01")


class CalculationIssue(ValueError):
    """A contract term is too unclear or unsupported for a reliable calculation."""


def _money(value: Decimal) -> Decimal:
    """Round a baht amount to satang using conventional half-up rounding."""
    return value.quantize(CENT)


def _year_fraction(start: date, end: date, convention: str | None) -> Decimal:
    if end < start:
        raise CalculationIssue("A calculation end date precedes its start date.")
    days = (end - start).days
    if convention == "360_day":
        return Decimal(days) / Decimal(360)
    if convention == "365_day":
        return Decimal(days) / Decimal(365)
    if convention == "actual_actual":
        cursor = start
        fraction = ZERO
        while cursor < end:
            next_year = date(cursor.year + 1, 1, 1)
            segment_end = min(end, next_year)
            fraction += Decimal((segment_end - cursor).days) / Decimal(
                366 if _is_leap_year(cursor.year) else 365
            )
            cursor = segment_end
        return fraction
    raise CalculationIssue("A day-count convention is required for this date range.")


def _is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _period_units(rate: InterestRate, start: date, end: date) -> Decimal:
    if end < start:
        raise CalculationIssue("An interest period ends before it starts.")
    days = (end - start).days
    if rate.period == "daily":
        return Decimal(days)
    if rate.period == "weekly":
        if days % 7 and rate.day_count_convention is None:
            raise CalculationIssue(
                "A day-count convention is needed to prorate a partial weekly period."
            )
        if days % 7:
            return _year_fraction(start, end, rate.day_count_convention) * Decimal(52)
        return Decimal(days) / Decimal(7)
    if rate.period == "monthly":
        whole_months = (end.year - start.year) * 12 + end.month - start.month
        if start.day == end.day and whole_months >= 0:
            return Decimal(whole_months)
        if rate.day_count_convention is None:
            raise CalculationIssue(
                "A day-count convention is needed to prorate a partial monthly period."
            )
        return _year_fraction(start, end, rate.day_count_convention) * Decimal(12)
    if rate.period == "yearly":
        if (start.month, start.day) == (end.month, end.day):
            return Decimal(end.year - start.year)
        if rate.day_count_convention is None:
            raise CalculationIssue(
                "A day-count convention is needed to calculate a partial yearly period."
            )
        return _year_fraction(start, end, rate.day_count_convention)
    raise CalculationIssue("The interest rate period is missing or unsupported.")


def calculate_interest(
    rate: InterestRate,
    principal: Decimal,
    start: date,
    end: date,
) -> Decimal:
    """Calculate one rate's interest for its dated span, before satang rounding."""
    if rate.rate_percent is None or rate.period is None or rate.method is None:
        raise CalculationIssue("An interest rate, period, or calculation method is missing.")
    if rate.basis == "outstanding_balance":
        raise CalculationIssue(
            "Outstanding-balance interest requires a principal allocation for each payment."
        )
    if rate.basis is None:
        raise CalculationIssue("The interest principal basis is missing.")
    if principal <= ZERO:
        raise CalculationIssue("The principal used for interest must be positive.")

    units = _period_units(rate, start, end)
    periodic_rate = rate.rate_percent / HUNDRED
    if rate.method in ("simple", "flat"):
        return principal * periodic_rate * units
    if rate.method == "compound":
        if rate.compounding_frequency is None:
            raise CalculationIssue("Compound interest requires its compounding frequency.")
        # Convert the quoted periodic rate to the matching compounding interval.
        periods_per_year = {
            "daily": Decimal(365),
            "weekly": Decimal(52),
            "monthly": Decimal(12),
            "yearly": ONE,
        }[rate.period]
        compounds_per_year = {
            "daily": Decimal(365),
            "monthly": Decimal(12),
            "quarterly": Decimal(4),
            "yearly": ONE,
        }[rate.compounding_frequency]
        annual_nominal_rate = periodic_rate * periods_per_year
        compound_rate = annual_nominal_rate / compounds_per_year
        if rate.day_count_convention is None:
            raise CalculationIssue(
                "Compound interest requires a day-count convention to calculate dated accrual."
            )
        years = _year_fraction(start, end, rate.day_count_convention)
        exponent = years * compounds_per_year
        try:
            with localcontext() as context:
                context.prec = 32
                growth = context.power(ONE + compound_rate, exponent)
        except (InvalidOperation, OverflowError) as exc:
            raise CalculationIssue("The compound-interest terms could not be evaluated.") from exc
        return principal * (growth - ONE)
    raise CalculationIssue("The interest calculation method is unsupported.")


def _overlaps(left: tuple[date, date], right: tuple[date, date]) -> bool:
    return max(left[0], right[0]) < min(left[1], right[1])


def _rate_interval(rate: InterestRate, loan: LoanInput) -> tuple[date, date]:
    start = rate.starts_on or loan.contract.money_received_date
    end = rate.ends_on or loan.contract.end_date
    if start is None or end is None:
        raise CalculationIssue("Interest start and end dates are required to calculate cost.")
    if end < start:
        raise CalculationIssue("An interest date range is invalid.")
    return start, end


def _principal_for_rate(rate: InterestRate, loan: LoanInput) -> Decimal:
    if rate.basis == "gross_principal":
        principal = loan.loan.gross_amount_baht
    elif rate.basis == "net_amount_received":
        principal = loan.loan.net_amount_received_baht
    elif rate.basis == "outstanding_balance":
        raise CalculationIssue(
            "Outstanding-balance interest requires a principal allocation for each payment."
        )
    else:
        raise CalculationIssue("The interest principal basis is missing.")
    if principal is None:
        raise CalculationIssue(f"The amount required for the {rate.basis} basis is missing.")
    return principal


def _calculate_all_interest(loan: LoanInput, warnings: list[str]) -> Decimal | None:
    rates = loan.interest_rates
    if not rates:
        warnings.append("No interest rates were extracted; zero interest cannot be assumed.")
        return None

    resolved: list[tuple[InterestRate, date, date]] = []
    rate_issue = False
    for index, rate in enumerate(rates, start=1):
        try:
            start, end = _rate_interval(rate, loan)
            resolved.append((rate, start, end))
        except CalculationIssue as exc:
            warnings.append(f"Interest rate {index}: {exc}")
            rate_issue = True

    # Alternatives remain unresolved unless there is only one rate in the group.
    relationship_issue = False
    groups: dict[str, list[InterestRate]] = {}
    for rate, _, _ in resolved:
        if rate.relationship_group:
            groups.setdefault(rate.relationship_group, []).append(rate)
    for grouped_rates in groups.values():
        if len(grouped_rates) > 1 and any(
            rate.relationship_to_other_rates == "alternative" for rate in grouped_rates
        ):
            warnings.append("Alternative interest rates are present; the applicable one is unknown.")
            relationship_issue = True

    # A rate relationship is never inferred from date overlap.
    for i, (rate_a, start_a, end_a) in enumerate(resolved):
        for rate_b, start_b, end_b in resolved[i + 1 :]:
            if not _overlaps((start_a, end_a), (start_b, end_b)):
                continue
            same_group = bool(rate_a.relationship_group) and (
                rate_a.relationship_group == rate_b.relationship_group
            )
            explicitly_cumulative = (
                same_group
                and rate_a.relationship_to_other_rates == "cumulative"
                and rate_b.relationship_to_other_rates == "cumulative"
            )
            if explicitly_cumulative:
                compatible = (
                    rate_a.period == rate_b.period
                    and rate_a.method == rate_b.method
                    and rate_a.basis == rate_b.basis
                    and rate_a.compounding_frequency == rate_b.compounding_frequency
                    and rate_a.day_count_convention == rate_b.day_count_convention
                    and (start_a, end_a) == (start_b, end_b)
                    and rate_a.method in ("simple", "flat")
                )
                if not compatible:
                    warnings.append(
                        "Overlapping cumulative rates have incompatible terms or date ranges."
                    )
                    relationship_issue = True
            elif same_group and (
                rate_a.relationship_to_other_rates == "alternative"
                or rate_b.relationship_to_other_rates == "alternative"
            ):
                warnings.append(
                    "Alternative interest rates overlap; the applicable alternative is unknown."
                )
                relationship_issue = True
            else:
                warnings.append(
                    "Interest rates overlap without an explicit compatible cumulative relationship."
                )
                relationship_issue = True

    # Sequential rates need an explicit order and non-overlapping ranges.
    sequential = [item for item in resolved if item[0].relationship_to_other_rates == "sequential"]
    if len(sequential) > 1:
        if any(item[0].sequence_order is None for item in sequential):
            warnings.append("Sequential interest rates require sequence_order for every rate.")
            relationship_issue = True
        elif len({item[0].sequence_order for item in sequential}) != len(sequential):
            warnings.append("Sequential interest rates have duplicate sequence_order values.")
            relationship_issue = True
        else:
            by_order = sorted(sequential, key=lambda item: item[0].sequence_order or 0)
            for earlier, later in zip(by_order, by_order[1:]):
                if earlier[2] > later[1]:
                    warnings.append(
                        "Sequential rate order conflicts with overlapping date ranges."
                    )
                    relationship_issue = True

    if relationship_issue:
        return None

    known_total = ZERO
    for index, (rate, start, end) in enumerate(resolved, start=1):
        try:
            principal = _principal_for_rate(rate, loan)
            known_total += calculate_interest(rate, principal, start, end)
        except CalculationIssue as exc:
            warnings.append(f"Interest rate {index}: {exc}")
            rate_issue = True
    if len(resolved) != len(rates) or rate_issue:
        return None
    return _money(known_total)


def calculate_fees(fees: Iterable[Fee], warnings: list[str]) -> tuple[Decimal | None, Decimal | None]:
    """Return (all applicable fees, fees payable after disbursement)."""
    total = ZERO
    later = ZERO
    unknown = False
    for fee in fees:
        if fee.applies is None:
            warnings.append(f"Fee {fee.name or '(unnamed)'}: applicability is unknown.")
            unknown = True
            continue
        if not fee.applies:
            continue
        if fee.amount_baht is None:
            warnings.append(f"Fee {fee.name or '(unnamed)'}: amount is missing.")
            unknown = True
            continue
        if fee.timing is None:
            warnings.append(f"Fee {fee.name or '(unnamed)'}: payment timing is unknown.")
            unknown = True
            continue
        total += fee.amount_baht
        if fee.timing != "deducted_upfront":
            if fee.timing == "other" and fee.due_date is None:
                warnings.append(
                    f"Fee {fee.name or '(unnamed)'}: due date is needed for 'other' timing."
                )
                unknown = True
            else:
                later += fee.amount_baht
    if unknown:
        return None, None
    return _money(total), _money(later)


def _calculate_penalty(penalty: Penalty, loan: LoanInput) -> Decimal:
    if penalty.triggered is not True:
        raise CalculationIssue("penalty trigger is not confirmed")
    if penalty.incurred_amount_baht is not None:
        return penalty.incurred_amount_baht
    if penalty.amount_baht is not None:
        return penalty.amount_baht
    if penalty.rate_percent is None or penalty.period is None or penalty.method is None:
        raise CalculationIssue("triggered penalty amount or complete rate terms are required")
    if penalty.starts_on is None or penalty.ends_on is None:
        raise CalculationIssue("triggered penalty date range is required")
    if penalty.basis == "gross_principal":
        principal = loan.loan.gross_amount_baht
    elif penalty.basis == "net_amount_received":
        principal = loan.loan.net_amount_received_baht
    else:
        raise CalculationIssue("penalty basis is missing or outstanding-balance based")
    if principal is None:
        raise CalculationIssue("principal for the penalty basis is missing")
    penalty_rate = InterestRate(
        rate_percent=penalty.rate_percent,
        period=penalty.period,
        method=penalty.method,
        basis=penalty.basis,
        compounding_frequency=penalty.compounding_frequency,
        day_count_convention=penalty.day_count_convention,
        starts_on=penalty.starts_on,
        ends_on=penalty.ends_on,
    )
    return calculate_interest(penalty_rate, principal, penalty.starts_on, penalty.ends_on)


def calculate_penalties(
    penalties: Iterable[Penalty], loan: LoanInput, warnings: list[str]
) -> Decimal | None:
    total = ZERO
    unknown = False
    for penalty in penalties:
        if penalty.triggered is False:
            continue
        if penalty.triggered is None:
            warnings.append(f"Penalty {penalty.name or '(unnamed)'}: trigger status is unknown.")
            unknown = True
            continue
        try:
            total += _calculate_penalty(penalty, loan)
        except CalculationIssue as exc:
            warnings.append(f"Penalty {penalty.name or '(unnamed)'}: {exc}.")
            unknown = True
    return None if unknown else _money(total)


def _valid_schedule(loan: LoanInput, warnings: list[str]) -> list[Repayment] | None:
    schedule = loan.repayment_schedule
    if schedule is None:
        warnings.append("Repayment schedule is missing; an actual-cash-flow rate cannot be calculated.")
        return None
    if schedule.complete is not True:
        warnings.append("Repayment schedule is not confirmed complete.")
        return None
    if not schedule.payments:
        warnings.append("Complete repayment schedule contains no payments.")
        return None
    if any(payment.date is None or payment.amount_baht is None for payment in schedule.payments):
        warnings.append("A scheduled repayment is missing its date or amount.")
        return None
    if loan.contract.money_received_date is None:
        warnings.append("Money received date is required for dated cash-flow analysis.")
        return None
    if any(payment.date < loan.contract.money_received_date for payment in schedule.payments):
        warnings.append("A repayment date precedes the date money was received.")
        return None
    return sorted(schedule.payments, key=lambda payment: payment.date or date.min)


def calculate_effective_annual_rate(
    net_amount_received: Decimal,
    received_date: date,
    cash_outflows: Iterable[tuple[date, Decimal]],
) -> Decimal:
    """Solve the dated XIRR cash-flow equation and return percentage points.

    The annualization uses actual elapsed days divided by 365. This is a
    conventional XIRR basis and is independent of the contract's interest
    accrual convention.
    """
    flows = [(received_date, net_amount_received)]
    flows.extend((when, -amount) for when, amount in cash_outflows)
    if net_amount_received <= ZERO or not any(amount < ZERO for _, amount in flows):
        raise CalculationIssue("Positive proceeds and at least one dated repayment are required.")
    if any(when < received_date for when, _ in flows):
        raise CalculationIssue("A cash flow precedes the money received date.")

    return _annual_rate([(Decimal((when - received_date).days) / YEAR_DAYS, amount)
                         for when, amount in flows])


def _annual_rate(flows: list[tuple[Decimal, Decimal]]) -> Decimal:
    def npv(rate: Decimal) -> Decimal:
        result = ZERO
        with localcontext() as context:
            context.prec = 32
            for years, amount in flows:
                try:
                    discount = context.power(ONE + rate, years)
                except (InvalidOperation, OverflowError) as exc:
                    raise CalculationIssue("Dated cash flows could not be evaluated.") from exc
                result += amount / discount
        return result

    low = Decimal("-0.999999999")
    high = ONE
    low_value = npv(low)
    high_value = npv(high)
    while low_value * high_value > ZERO and high < Decimal("1000000"):
        high *= Decimal(2)
        high_value = npv(high)
    if low_value * high_value > ZERO:
        raise CalculationIssue("Cash flows do not have a solvable annual rate in the supported range.")
    for _ in range(220):
        midpoint = (low + high) / Decimal(2)
        mid_value = npv(midpoint)
        if abs(mid_value) < Decimal("0.000000000001"):
            return (midpoint * HUNDRED).quantize(Decimal("0.000001"))
        if low_value * mid_value <= ZERO:
            high, high_value = midpoint, mid_value
        else:
            low, low_value = midpoint, mid_value
    return (((low + high) / Decimal(2)) * HUNDRED).quantize(Decimal("0.000001"))


def calculate_monthly_offer(principal: Decimal, terms: dict) -> LoanCalculationResult:
    """Calculate a disclosed monthly schedule using equal monthly periods."""
    months = terms["months"]
    fee = ZERO
    if "instalment" in terms:
        payment = Decimal(terms["instalment"].replace(",", ""))
        payments = [(month, payment) for month in range(1, months + 1)]
        interest = payment * months - principal
    else:
        interest = Decimal(terms["interest"].replace(",", ""))
        fee = Decimal(terms["fee"].replace(",", ""))
        payments = [(months, principal + interest + fee)]
    if principal <= ZERO or interest < ZERO or any(payment <= ZERO for _, payment in payments):
        raise ValueError("The monthly schedule conflicts with the disclosed principal.")

    total = _money(sum(payment for _, payment in payments))
    flows = [(ZERO, principal)] + [(Decimal(month) / 12, -payment) for month, payment in payments]
    warnings = [
        "Annualized using equal monthly periods because calendar payment dates were not supplied.",
        "The calculation assumes on-time payment. Conditional late charges are excluded.",
    ]
    try:
        rate = _annual_rate(flows)
    except CalculationIssue as error:
        rate = None
        warnings.append(f"Effective annual rate: {error}")
    return LoanCalculationResult(
        gross_loan_amount_baht=principal, net_amount_received_baht=principal,
        total_interest_baht=_money(interest), total_fees_baht=_money(fee),
        total_penalties_baht=_money(ZERO), total_borrowing_cost_baht=_money(total - principal),
        total_repayment_baht=total, effective_annual_rate_percent=rate,
        verdict=None, warnings=warnings, calculation_status="complete" if rate is not None else "partial",
    )


def _cash_outflows(
    schedule: list[Repayment], later_fees: Decimal, penalties: Decimal
) -> list[tuple[date, Decimal]]:
    # The schedule is treated as the dated repayment stream. Separately listed
    # later fees/penalties are added because the schema has no per-payment
    # indicator that would establish whether those charges are already included.
    outflows = [(payment.date, payment.amount_baht) for payment in schedule]
    if later_fees > ZERO or penalties > ZERO:
        raise CalculationIssue(
            "The schedule does not identify whether later fees or penalties are already included."
        )
    return outflows  # type: ignore[return-value]


def calculate_loan(loan: LoanInput) -> LoanCalculationResult:
    """Calculate costs and cash-flow rate, preserving unresolved terms as warnings."""
    warnings = list(loan.extraction_warnings)
    if loan.contract.money_received_date is None:
        warnings.append("Money received date is missing.")
    if loan.contract.end_date is None:
        warnings.append("Contract end date is missing.")
    if loan.loan.gross_amount_baht is None:
        warnings.append("Gross loan amount is missing.")
    if loan.loan.net_amount_received_baht is None:
        warnings.append("Net amount received is missing.")

    interest = _calculate_all_interest(loan, warnings)
    fees, later_fees = calculate_fees(loan.fees, warnings)
    penalties = calculate_penalties(loan.penalties, loan, warnings)

    borrowing_cost = None
    if interest is not None and fees is not None and penalties is not None:
        borrowing_cost = _money(interest + fees + penalties)

    # Upfront fees are part of borrowing cost and reduce net proceeds, but are
    # not added again to the contractual repayment amount.
    total_repayment: Decimal | None = None
    if (
        loan.loan.gross_amount_baht is not None
        and interest is not None
        and later_fees is not None
        and penalties is not None
    ):
        total_repayment = _money(
            loan.loan.gross_amount_baht + interest + later_fees + penalties
        )
        if any(fee.timing == "added_to_balance" and fee.applies for fee in loan.fees):
            warnings.append(
                "A fee added to balance may affect the interest principal; repayment total is incomplete."
            )
            total_repayment = None

    effective_rate: Decimal | None = None
    if loan.loan.net_amount_received_baht is not None and loan.contract.money_received_date:
        if fees is None or penalties is None:
            warnings.append("Effective annual rate: applicable fees or penalties are incomplete.")
            schedule = None
        else:
            schedule = _valid_schedule(loan, warnings)
        if schedule is not None:
            try:
                outflows = _cash_outflows(
                    schedule, later_fees or ZERO, penalties or ZERO
                )
                effective_rate = calculate_effective_annual_rate(
                    loan.loan.net_amount_received_baht,
                    loan.contract.money_received_date,
                    outflows,
                )
            except CalculationIssue as exc:
                warnings.append(f"Effective annual rate: {exc}")
            if total_repayment is not None:
                scheduled_total = _money(
                    sum((payment.amount_baht or ZERO for payment in schedule), ZERO)
                )
                if scheduled_total != total_repayment:
                    warnings.append(
                        "Complete schedule total does not match the calculated principal and charges."
                    )
                    total_repayment = None
                else:
                    total_repayment = scheduled_total
    else:
        warnings.append("Net proceeds and receipt date are required for effective annual rate.")

    stated_difference = None
    if borrowing_cost is not None and loan.stated_total_borrowing_cost_baht is not None:
        stated_difference = _money(borrowing_cost - loan.stated_total_borrowing_cost_baht)

    totals_complete = all(
        value is not None for value in (interest, fees, penalties, borrowing_cost, total_repayment)
    )
    status = "complete" if totals_complete and effective_rate is not None else (
        "partial" if totals_complete else "incomplete"
    )
    if status != "complete":
        verdict = None
    else:
        # Risk thresholds belong to the separate configurable rules engine.
        verdict = None

    reasons = ["Calculated borrowing cost from extracted contract terms."] if borrowing_cost is not None else []
    return LoanCalculationResult(
        gross_loan_amount_baht=loan.loan.gross_amount_baht,
        net_amount_received_baht=loan.loan.net_amount_received_baht,
        total_interest_baht=interest,
        total_fees_baht=fees,
        total_penalties_baht=penalties,
        total_borrowing_cost_baht=borrowing_cost,
        total_repayment_baht=total_repayment,
        effective_annual_rate_percent=effective_rate,
        stated_total_borrowing_cost_baht=loan.stated_total_borrowing_cost_baht,
        stated_cost_difference_baht=stated_difference,
        currency=loan.currency,
        verdict=verdict,
        reasons=reasons,
        warnings=warnings,
        calculation_status=status,
        safer_options=[],
    )


# Descriptive alias for callers that prefer a verb phrase.
calculate_loan_result = calculate_loan
