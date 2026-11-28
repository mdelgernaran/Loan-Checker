"""Validated API models for extracted loan terms and calculated results.

Rates are expressed in percentage points (``12`` means 12%). Monetary inputs
and outputs use ``Decimal`` to keep financial arithmetic out of binary floats.
Unknown extracted terms should be represented as ``None`` and explained in
``extraction_warnings`` rather than guessed.
"""

from __future__ import annotations

from datetime import date as Date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


RatePeriod = Literal["daily", "weekly", "monthly", "yearly"]
InterestMethod = Literal["simple", "compound", "flat"]
InterestBasis = Literal["gross_principal", "net_amount_received", "outstanding_balance"]
CompoundingFrequency = Literal["daily", "monthly", "quarterly", "yearly"]
DayCountConvention = Literal["360_day", "365_day", "actual_actual"]
RateRelationship = Literal["sequential", "cumulative", "alternative"]
CalculationStatus = Literal["complete", "partial", "incomplete"]
Verdict = Literal["red", "amber", "green"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LenderInfo(StrictModel):
    name: str | None = None
    type: str | None = Field(
        default=None,
        description="Extracted lender/product category; not a verified licence status.",
    )


class ContractInfo(StrictModel):
    reference: str | None = None
    money_received_date: Date | None = None
    end_date: Date | None = None

    @model_validator(mode="after")
    def validate_date_range(self) -> "ContractInfo":
        if (
            self.money_received_date
            and self.end_date
            and self.end_date < self.money_received_date
        ):
            raise ValueError("contract end_date must not precede money_received_date")
        return self


class LoanAmounts(StrictModel):
    gross_amount_baht: Decimal | None = Field(default=None, gt=0)
    net_amount_received_baht: Decimal | None = Field(default=None, gt=0)


class InterestRate(StrictModel):
    rate_percent: Decimal | None = Field(
        default=None, ge=0, description="Percentage points; 12 means 12%.",
    )
    period: RatePeriod | None = None
    method: InterestMethod | None = Field(
        default=None,
        description="simple, compound, or flat; null means the contract is unclear.",
    )
    basis: InterestBasis | None = None
    compounding_frequency: CompoundingFrequency | None = Field(
        default=None,
        description="Required to calculate compound interest when specified by the contract.",
    )
    day_count_convention: DayCountConvention | None = None
    relationship_group: str | None = Field(
        default=None,
        description="Groups rates whose relationship is described together.",
    )
    relationship_to_other_rates: RateRelationship | None = Field(
        default=None,
        description="Whether this rate is sequential, cumulative, or an alternative; never inferred.",
    )
    sequence_order: int | None = Field(
        default=None,
        ge=1,
        description="Order in which to apply this rate when the relationship is sequential.",
    )
    starts_on: Date | None = None
    ends_on: Date | None = None
    source_text: str | None = None

    @model_validator(mode="after")
    def validate_date_range(self) -> "InterestRate":
        if self.starts_on and self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("interest ends_on must not precede starts_on")
        return self


class Fee(StrictModel):
    name: str | None = None
    amount_baht: Decimal | None = Field(default=None, ge=0)
    timing: Literal["deducted_upfront", "paid_at_end", "added_to_balance", "other"] | None = None
    due_date: Date | None = None
    applies: bool | None = Field(default=None, description="Null means applicability is unclear.")
    source_text: str | None = None


class Penalty(StrictModel):
    name: str | None = None
    amount_baht: Decimal | None = Field(default=None, ge=0)
    rate_percent: Decimal | None = Field(default=None, ge=0)
    period: RatePeriod | None = None
    method: InterestMethod | None = None
    basis: InterestBasis | None = None
    compounding_frequency: CompoundingFrequency | None = None
    day_count_convention: DayCountConvention | None = None
    starts_on: Date | None = None
    ends_on: Date | None = None
    condition: str | None = None
    triggered: bool | None = Field(default=None, description="Whether the penalty condition occurred.")
    incurred_amount_baht: Decimal | None = Field(default=None, ge=0)
    incurred_on: Date | None = None
    source_text: str | None = None

    @model_validator(mode="after")
    def validate_date_range(self) -> "Penalty":
        if self.starts_on and self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("penalty ends_on must not precede starts_on")
        return self


class Repayment(StrictModel):
    date: Date | None = None
    amount_baht: Decimal | None = Field(default=None, gt=0)
    description: str | None = None


class RepaymentSchedule(StrictModel):
    payments: list[Repayment] = Field(default_factory=list)
    complete: bool | None = Field(
        default=None,
        description="True only when extraction confirms all scheduled repayments are included.",
    )


class LoanInput(StrictModel):
    """Structured terms extracted from a contract, app screen, or message."""

    lender: LenderInfo = Field(default_factory=LenderInfo)
    contract: ContractInfo = Field(default_factory=ContractInfo)
    loan: LoanAmounts = Field(default_factory=LoanAmounts)
    currency: str = Field(default="THB", pattern=r"^[A-Z]{3}$")
    interest_rates: list[InterestRate] = Field(default_factory=list)
    fees: list[Fee] = Field(default_factory=list)
    penalties: list[Penalty] = Field(default_factory=list)
    stated_total_borrowing_cost_baht: Decimal | None = Field(default=None, ge=0)
    repayment_schedule: RepaymentSchedule | None = None
    extraction_warnings: list[str] = Field(default_factory=list)


class LoanCalculationResult(StrictModel):
    """Calculation result; required frontend fields retain AGENTS.md names."""

    gross_loan_amount_baht: Decimal | None = None
    net_amount_received_baht: Decimal | None = None
    total_interest_baht: Decimal | None = None
    total_fees_baht: Decimal | None = None
    total_penalties_baht: Decimal | None = None
    total_borrowing_cost_baht: Decimal | None = None
    total_repayment_baht: Decimal | None = None
    effective_annual_rate_percent: Decimal | None = None
    stated_total_borrowing_cost_baht: Decimal | None = None
    stated_cost_difference_baht: Decimal | None = None
    currency: str = Field(default="THB", pattern=r"^[A-Z]{3}$")
    verdict: Verdict | None = Field(
        description="Null when the calculation is incomplete or risk cannot be assessed reliably."
    )
    reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    calculation_status: CalculationStatus
    safer_options: list[str] = Field(default_factory=list)
