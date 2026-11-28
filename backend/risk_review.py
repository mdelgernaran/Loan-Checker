"""Explain why an offer with an unassessed verdict needs further review."""

from decimal import Decimal

from backend.models import LoanCalculationResult, LoanInput


def review_reasons(
    loan: LoanInput, result: LoanCalculationResult, repayment: Decimal | None
) -> list[dict[str, str]]:
    reasons = []
    proceeds = loan.loan.net_amount_received_baht
    if repayment is not None and proceeds is not None and repayment >= proceeds:
        cost = repayment - proceeds
        reasons.append({
            "en": f"The available figures show ฿{repayment:,.2f} in repayments on ฿{proceeds:,.2f} received, a difference of ฿{cost:,.2f}.",
            "th": f"ข้อมูลที่มีระบุว่าต้องชำระคืน {repayment:,.2f} บาท จากเงินที่ได้รับ {proceeds:,.2f} บาท คิดเป็นส่วนต่าง {cost:,.2f} บาท",
        })
    else:
        reasons.append({
            "en": "Check the total repayment and the amount you actually receive against the original contract.",
            "th": "ตรวจสอบยอดชำระคืนทั้งหมดและจำนวนเงินที่ได้รับจริงกับสัญญาต้นฉบับ",
        })

    if result.effective_annual_rate_percent is None:
        reasons.append({
            "en": "The available terms do not establish an effective annual rate. Check the payment dates, amounts, and any fees.",
            "th": "ข้อมูลที่มียังไม่เพียงพอสำหรับคำนวณอัตราดอกเบี้ยที่แท้จริงต่อปี ควรตรวจสอบวันชำระ ยอดชำระ และค่าธรรมเนียม",
        })

    reasons.append({
        "en": "This scan did not verify the lender or assess whether the payments fit your income and expenses.",
        "th": "การสแกนนี้ยังไม่ได้ยืนยันข้อมูลผู้ให้กู้หรือประเมินว่ายอดชำระเหมาะกับรายได้และค่าใช้จ่ายของคุณหรือไม่",
    })
    return reasons


def assess_demo_risk(result: LoanCalculationResult, *, no_late_fee: bool):
    """Screen disclosed terms using demo thresholds, independent of licensing."""
    rate = result.effective_annual_rate_percent
    if result.calculation_status != "complete" or rate is None:
        return "amber", True, []
    if rate >= 100:
        return "red", False, [{
            "en": "The effective annual rate is at least 100%, indicating very high borrowing cost under the demo rules.",
            "th": "อัตราดอกเบี้ยที่แท้จริงต่อปีตั้งแต่ 100% ขึ้นไป จัดเป็นต้นทุนสูงมากตามเกณฑ์สาธิต",
        }]
    if 0 <= rate <= 25 and result.total_fees_baht == 0 and no_late_fee:
        return "green", False, [{
            "en": "The effective annual rate is at most 25%, with no calculated fees and an explicit statement of no late fee.",
            "th": "อัตราดอกเบี้ยที่แท้จริงต่อปีไม่เกิน 25% ไม่มีค่าธรรมเนียมที่คำนวณได้ และเอกสารระบุว่าไม่มีค่าปรับล่าช้า",
        }]
    return "amber", False, [{
        "en": "Review the annualized cost and fees before borrowing. The offer does not meet the lower-risk demo criteria.",
        "th": "ตรวจสอบต้นทุนต่อปีและค่าธรรมเนียมก่อนกู้ ข้อเสนอนี้ยังไม่เข้าเกณฑ์ความเสี่ยงต่ำของระบบสาธิต",
    }]
