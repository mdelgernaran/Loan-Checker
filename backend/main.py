"""FastAPI entry point for DOCX loan analysis."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from fastapi import FastAPI, File, HTTPException, UploadFile

from contractextracter import extract_contract
from statementextractor import extract_statement
from backend.calculator import calculate_loan
from backend.contract_input import to_loan_input

app = FastAPI(title="Loan Checker API")


@app.post("/api/analyze")
async def analyze_contract(file: UploadFile = File(...)) -> dict[str, Any]:
    """Accept a DOCX contract and return the extracted/calculated JSON."""
    filename = file.filename or "contract.docx"
    if not filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Upload a .docx contract")

    suffix = Path(filename).suffix or ".docx"
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
            temporary.write(await file.read())
            temporary_path = Path(temporary.name)
        extracted = extract_contract(temporary_path)
        loan = to_loan_input(extracted)
        result = calculate_loan(loan).model_dump(mode="json")
        if loan.repayment_schedule and loan.repayment_schedule.complete:
            result["scheduled_repayment_baht"] = extracted["total_repayment_baht"]
        return result
    except (ValueError, KeyError, OSError, BadZipFile, ParseError) as error:
        raise HTTPException(status_code=422, detail=f"Could not extract contract: {error}") from error
    finally:
        if "temporary_path" in locals():
            temporary_path.unlink(missing_ok=True)


@app.post("/api/analyze-statement")
async def analyze_statement(file: UploadFile = File(...)) -> dict[str, Any]:
    """Accept a bank statement screenshot and return income/spending totals."""
    filename = file.filename or "statement.png"
    allowed = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".txt"}
    suffix = Path(filename).suffix.lower() or ".png"
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail="Upload a bank statement image")

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
            temporary.write(await file.read())
            temporary_path = Path(temporary.name)
        if suffix == ".txt":
            return extract_statement(temporary_path, ocr_text=temporary_path.read_text(encoding="utf-8"))
        return extract_statement(temporary_path)
    except (RuntimeError, ValueError, OSError, UnicodeError) as error:
        raise HTTPException(status_code=422, detail=f"Could not extract statement: {error}") from error
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
