"""Deterministic extraction of loan terms from Thai/English DOCX contracts."""

from __future__ import annotations

import json
import re
import sys
import zipfile
from datetime import date
from pathlib import Path
from typing import Any, Iterable
from xml.etree import ElementTree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = {"w": W_NS}


def _docx_blocks(path: str | Path) -> list[str]:
    """Read paragraphs and table rows without requiring python-docx."""
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    body = root.find("w:body", W)
    if body is None:
        return []
    blocks: list[str] = []
    for element in body:
        if element.tag == f"{{{W_NS}}}p":
            value = "".join(node.text or "" for node in element.findall(".//w:t", W)).strip()
            if value:
                blocks.append(value)
        elif element.tag == f"{{{W_NS}}}tbl":
            for row in element.findall("w:tr", W):
                cells = [
                    "".join(node.text or "" for node in cell.findall(".//w:t", W)).strip()
                    for cell in row.findall("w:tc", W)
                ]
                if any(cells):
                    blocks.append(" | ".join(cells))
    return blocks


def _match(text: str, patterns: Iterable[str]) -> str | None:
    for pattern in patterns:
        found = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if found:
            return found.group(1).strip()
    return None


def _number(value: str | None) -> float | None:
    if not value:
        return None
    found = re.search(r"-?[\d,]+(?:\.\d+)?", value.replace(" ", ""))
    return float(found.group().replace(",", "")) if found else None


def _date_iso(value: str | None) -> str | None:
    if not value:
        return None
    found = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", value)
    if not found:
        return None
    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    month = months.get(found.group(2).lower()[:3])
    year = int(found.group(3))
    if month is None:
        return None
    if year >= 2400:
        year -= 543
    try:
        return date(year, month, int(found.group(1))).isoformat()
    except ValueError:
        return None


def _schedule(blocks: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for block in blocks:
        cells = [cell.strip() for cell in block.split("|")]
        if len(cells) < 5 or not cells[0].isdigit():
            continue
        principal, interest, payment = (_number(cells[-3]), _number(cells[-2]), _number(cells[-1]))
        if principal is None or interest is None or payment is None:
            continue
        rows.append({
            "number": int(cells[0]),
            "due_date": _date_iso(cells[1]),
            "principal_baht": principal,
            "interest_baht": interest,
            "payment_baht": payment,
        })
    return rows


def extract_contract(path: str | Path) -> dict[str, Any]:
    """Extract a generalized loan JSON object from a DOCX contract."""
    return _extract_blocks(_docx_blocks(path))


def extract_contract_image(path: str | Path) -> dict[str, Any]:
    """Read a loan photo and extract terms that are visible in its OCR text."""
    from backend.ocr import read_image_text

    return parse_contract_image_text(read_image_text(path, config="--psm 6"))


def parse_contract_image_text(text: str) -> dict[str, Any]:
    blocks = [line.strip() for line in text.splitlines() if line.strip()]
    extracted = _extract_blocks(blocks)
    text = "\n".join(blocks)
    amount = r"(\d+(?:,\d{3})*(?:\.\d{1,2})?)(?![\d,.])"
    currency = r"(?:THB|฿|บาท)"
    labels = (
        ("amount_received_baht", r"principal received|net amount received|ยอดเงินที่ได้รับจริง"),
        ("stated_repayment_baht", r"total due at maturity|total repayment(?: amount)?|ยอดชำระคืนทั้งหมด|ยอดชำระรวม"),
    )
    for field, label in labels:
        # Require an explicit currency marker and an unambiguous amount on the label's line.
        prefix = rf"^(?:{label})[ \t]*[:：]?[ \t]*"
        match = re.search(
            rf"{prefix}(?:{currency}[ \t]*{amount}|{amount}[ \t]*{currency})[ \t]*$",
            text,
            re.IGNORECASE | re.MULTILINE,
        )
        if match:
            extracted[field] = _number(match.group(1) or match.group(2))
    if not any(extracted.get(field) is not None for field in (
        "principal_baht", "amount_received_baht", "stated_repayment_baht", "total_repayment_baht",
    )):
        raise ValueError("No recognizable loan amounts were found")
    return extracted


def _extract_blocks(blocks: list[str]) -> dict[str, Any]:
    text = "\n".join(blocks)

    lender = _match(text, [
        r"Lender\)\s*:\s*(.*?)(?=Company ID|เลขทะเบียน|Borrower|ผู้กู้)",
        r"Lender\s*:\s*(.*?)(?=Borrower|ผู้กู้|\n|$)",
    ])
    lender = re.sub(r"\s*\(fictional\).*", "", lender or "", flags=re.I).strip() or None
    lender_type = "finance_company" if lender and re.search(r"finance|ไฟแนนซ์", lender, re.I) else "company" if lender else None

    principal = _number(_match(text, [r"principal of\s+THB\s*([\d,]+(?:\.\d+)?)", r"เงินต้นจำนวน\s*([\d,]+(?:\.\d+)?)\s*บาท"]))
    received = _number(_match(text, [r"Net amount received\)?\s*:\s*([\d,]+(?:\.\d+)?)", r"จำนวนเงินที่ผู้กู้ได้รับจริง\s*(?:\([^)]*\))?\s*:\s*([\d,]+(?:\.\d+)?)"]))
    upfront_text = _match(text, [r"Upfront deductions\)?\s*:\s*(.*?)(?=\n|$)", r"ค่าธรรมเนียมหรือเงินที่หักก่อนจ่าย\s*:\s*(.*?)(?=\n|$)"]) or ""
    upfront = 0.0 if re.search(r"none|ไม่มี", upfront_text, re.I) else (_number(upfront_text) or 0.0)

    reference = _match(text, [r"Transfer reference\)?\s*:\s*(.*?)(?=Upfront deductions|ค่าธรรมเนียม|\n|$)", r"รายละเอียด/เลขอ้างอิงการโอน(?:\s*\([^)]*\))?\s*:\s*(.*?)(?=ค่าธรรมเนียม|\n|$)"])
    arrives = _date_iso(_match(text, [r"Disbursement date\)?\s*:\s*(.*?)(?=Net amount|จำนวนเงิน|\n|$)", r"วันที่จ่ายเงินกู้\s*\([^)]*\)\s*:\s*([^\n]+)"]))
    ends = _date_iso(_match(text, [r"ending\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})", r"งวดสุดท้ายวันที่\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})"]))

    rate = _number(_match(text, [r"Interest rate\)?\s*:\s*([\d.]+)\s*%", r"อัตราดอกเบี้ย\s*\([^)]*\)\s*:\s*([\d.]+)\s*%"]))
    rate_period = "annual" if re.search(r"per annum|ต่อปี", text, re.I) else None
    method = _match(text, [r"Interest calculation method\)?\s*:\s*(.*?)(?=Compounding|การทบต้น|\n|$)", r"วิธีคำนวณดอกเบี้ย\s*\([^)]*\)\s*:\s*(.*?)(?=Compounding|การทบต้น|\n|$)"])
    compounding = _match(text, [r"Compounding\)?\s*:\s*(.*?)(?=Processing fee|ค่าธรรมเนียมดำเนินการ|\n|$)", r"การทบต้น\s*\([^)]*\)\s*:\s*(.*?)(?=Processing fee|ค่าธรรมเนียมดำเนินการ|\n|$)"])
    default_interest = _match(text, [r"Default interest\)?\s*:\s*(.*?)(?=Acceleration|การเรียกให้ชำระ|\n|$)", r"ดอกเบี้ยผิดนัด\s*\([^)]*\)\s*:\s*(.*?)(?=Acceleration|การเรียกให้ชำระ|\n|$)"])

    schedule = _schedule(blocks)
    total_repayment = round(sum(row["payment_baht"] for row in schedule), 2) if schedule else None
    total_interest = round(sum(row["interest_baht"] for row in schedule), 2) if schedule else None
    total_cost = round(total_repayment - received, 2) if total_repayment is not None and received is not None else None
    penalties = {
        "default_interest": default_interest,
        "grace_period_days": _number(_match(text, [r"Grace period\)?\s*:\s*(\d+)\s*days", r"ระยะเวลาผ่อนผัน\s*\([^)]*\)\s*:\s*(\d+)\s*วัน"])),
        "early_repayment_fee": 0.0 if re.search(r"without an early repayment fee|ไม่มีค่าธรรมเนียมการชำระก่อนกำหนด", text, re.I) else None,
        "acceleration_terms": _match(text, [r"Acceleration\)?\s*:\s*(.*?)(?=\n|$)", r"การเรียกให้ชำระหนี้ทั้งหมดก่อนกำหนด\s*\([^)]*\)\s*:\s*(.*?)(?=\n|$)"]),
    }

    return {
        "schema_version": "loan-extraction.v1",
        "lender": {"name": lender, "type": lender_type},
        "contract_end_date": ends,
        "loan_reference": re.sub(r"\s+", " ", reference or "").strip() or None,
        "principal_baht": principal,
        "amount_received_baht": received,
        "date_money_arrives": arrives,
        "fees": {"upfront_deductions_baht": upfront},
        "interest_terms": [
            {"kind": "quoted", "rate_percent": rate, "rate_period": rate_period, "calculation_method": method},
            {"kind": "compounding", "terms": compounding},
            {"kind": "scheduled_interest", "total_baht": total_interest, "period": "repayment_schedule"},
            {"kind": "default", "terms": default_interest},
        ],
        "penalties": penalties,
        "repayment_schedule": schedule,
        "total_repayment_baht": total_repayment,
        "total_borrowing_cost_baht": total_cost,
        "cost_definition": "total scheduled repayments minus amount actually received",
    }


def main() -> None:
    if len(sys.argv) not in (2, 3):
        raise SystemExit("Usage: python extraction.py CONTRACT.docx [OUTPUT.json]")
    sys.stdout.reconfigure(encoding="utf-8")
    output = Path(sys.argv[2]) if len(sys.argv) == 3 else Path("backend/data/extracted_loan.json")
    result = extract_contract(sys.argv[1])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\nJSON written to {output}")


if __name__ == "__main__":
    main()
