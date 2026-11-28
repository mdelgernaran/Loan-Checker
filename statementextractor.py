"""Extract incoming and outgoing transactions from a bank statement image.

OCR is intentionally kept separate from parsing so the parser can be tested
with OCR text and can later be connected to another OCR or vision provider.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

AMOUNT_RE = re.compile(
    r"(?P<sign>[+-])?\s*(?:฿|THB|บาท)?\s*"
    r"(?P<amount>\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+\.\d{1,2})\b",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"(?P<day>\d{1,2})[/-](?P<month>\d{1,2})[/-](?P<year>\d{2,4})")
INCOME_WORDS = re.compile(
    r"\b(credit|credited|deposit|deposited|received|income|salary|refund|cashback|transfer in|เงินเข้า|รับเงิน|ฝาก)\b",
    re.IGNORECASE,
)
SPENDING_WORDS = re.compile(
    r"\b(debit|debited|withdrawal|withdrawn|payment|paid|purchase|spend|spent|transfer out|fee|เงินออก|โอนออก|ชำระ|ถอน|ค่าธรรมเนียม)\b",
    re.IGNORECASE,
)
NON_TRANSACTION_WORDS = re.compile(
    r"\b(balance|available|account number|opening|closing|ยอดคงเหลือ|เลขที่บัญชี)\b",
    re.IGNORECASE,
)


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    match = DATE_RE.search(value)
    if not match:
        return None
    year = int(match.group("year"))
    if year < 100:
        year += 2000
    if year >= 2400:
        year -= 543
    try:
        return date(year, int(match.group("month")), int(match.group("day"))).isoformat()
    except ValueError:
        return None


def _amounts(line: str) -> list[tuple[float, str | None]]:
    values = []
    for match in AMOUNT_RE.finditer(line):
        values.append((float(match.group("amount").replace(",", "")), match.group("sign")))
    return values


def _direction(line: str, sign: str | None) -> str | None:
    if sign == "+" or INCOME_WORDS.search(line):
        return "income"
    if sign == "-" or SPENDING_WORDS.search(line):
        return "spending"
    return None


def parse_statement_text(text: str) -> dict[str, Any]:
    """Parse OCR text into transactions and income/spending totals."""
    transactions: list[dict[str, Any]] = []
    for raw_line in text.splitlines():
        line = " ".join(raw_line.split())
        if not line or NON_TRANSACTION_WORDS.search(line):
            continue
        amounts = _amounts(line)
        if len(amounts) != 1:
            continue
        amount, sign = amounts[0]
        direction = _direction(line, sign)
        if direction is None:
            continue
        date_match = DATE_RE.search(line)
        description = DATE_RE.sub("", line, count=1).strip(" -:|\t")
        transactions.append({
            "date": _iso_date(date_match.group(0) if date_match else None),
            "description": description,
            "amount_baht": amount,
            "direction": direction,
            "raw_text": raw_line.strip(),
        })

    income = round(sum(item["amount_baht"] for item in transactions if item["direction"] == "income"), 2)
    spending = round(sum(item["amount_baht"] for item in transactions if item["direction"] == "spending"), 2)
    return {
        "schema_version": "statement-extraction.v1",
        "currency": "THB",
        "transactions": transactions,
        "total_income_baht": income,
        "total_spending_baht": spending,
        "net_change_baht": round(income - spending, 2),
        "transactions_found": len(transactions),
    }


def extract_statement(image_path: str | Path, *, ocr_text: str | None = None) -> dict[str, Any]:
    """OCR a statement screenshot and calculate its income and spending totals.

    Pass ``ocr_text`` when an OCR/vision service has already read the image.
    Otherwise this function uses the optional ``pytesseract`` and ``Pillow``
    packages. Tesseract itself must also be installed on the computer.
    """
    if ocr_text is None:
        try:
            import pytesseract
            from PIL import Image
        except ImportError as error:
            raise RuntimeError("Install Pillow and pytesseract to read screenshots") from error
        try:
            image = Image.open(image_path)
            try:
                ocr_text = pytesseract.image_to_string(image, lang="eng+tha")
            except pytesseract.TesseractError:
                ocr_text = pytesseract.image_to_string(image, lang="eng")
        except OSError as error:
            raise ValueError(f"Could not read statement image: {error}") from error

    result = parse_statement_text(ocr_text)
    result["source_file"] = str(image_path)
    if not result["transactions"]:
        result["warning"] = "No clear income or spending transactions were found. Check the screenshot or OCR text."
    return result


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python statementextractor.py STATEMENT_IMAGE")
    output = extract_statement(sys.argv[1])
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
