"""Extract incoming and outgoing transactions from a bank statement image.

OCR is intentionally kept separate from parsing so the parser can be tested
with OCR text and can later be connected to another OCR or vision provider.
"""

from __future__ import annotations

import json
import unicodedata
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

from backend.ocr import read_image_text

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


def _closing_balance(text: str) -> dict[str, Any]:
    text = unicodedata.normalize("NFC", text).translate(str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789"))
    text = re.sub(r"(?<=[\u0e01-\u0e4e])[^\S\n]+(?=[\u0e01-\u0e4e])", "", text)
    label = re.compile(r"\b(?:closing|ending) (?:account )?balance\b|ยอด(?:เงิน)?คงเหลือปลายงวด", re.I)
    amounts = set()
    dates = set()

    for line in text.splitlines():
        found = label.search(line)
        if found:
            values = _amounts(line[found.end():])
            if len(values) == 1:
                amount, sign = values[0]
                amounts.add(-amount if sign == "-" else amount)

        period = re.search(r"statement period\s*[:：]?\s*(.*)", line, re.I)
        if not period:
            continue
        end_dates = re.findall(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", period[1])
        if len(end_dates) == 2:
            for fmt in ("%d %b %Y", "%d %B %Y"):
                try:
                    dates.add(datetime.strptime(end_dates[-1], fmt).date().isoformat())
                    break
                except ValueError:
                    continue
        else:
            numeric_dates = DATE_RE.findall(period[1])
            if len(numeric_dates) == 2:
                end = _iso_date("/".join(numeric_dates[-1]))
                if end:
                    dates.add(end)

    if len(amounts) == len(dates) == 1:
        return {"closing_balance_baht": amounts.pop(), "balance_as_of": dates.pop()}
    return {}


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
        **_closing_balance(text),
    }


def extract_statement(image_path: str | Path, *, ocr_text: str | None = None) -> dict[str, Any]:
    """OCR a statement screenshot and calculate its income and spending totals.

    Pass ``ocr_text`` when an OCR/vision service has already read the image.
    Otherwise this function uses the optional ``pytesseract`` and ``Pillow``
    packages. Tesseract itself must also be installed on the computer.
    """
    if ocr_text is None:
        result = parse_statement_text(read_image_text(image_path))
        if "closing_balance_baht" not in result:
            retry = parse_statement_text(read_image_text(
                image_path, config="--psm 6", enhance=True, orientation_confidence=2,
            ))
            if retry["transactions_found"] > result["transactions_found"]:
                result = retry
            elif "closing_balance_baht" in retry:
                result.update({
                    "closing_balance_baht": retry["closing_balance_baht"],
                    "balance_as_of": retry["balance_as_of"],
                })
    else:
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
