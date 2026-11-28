"""FastAPI entry point for loan and bank statement analysis."""

from __future__ import annotations

import tempfile
from decimal import Decimal
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from fastapi import FastAPI, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from contractextracter import extract_contract, extract_contract_image
from statementextractor import extract_statement
from backend.calculator import calculate_loan, calculate_monthly_offer
from backend.contract_input import to_loan_input
from backend.ocr import IMAGE_SUFFIXES
from backend.risk_review import assess_demo_risk, review_reasons

app = FastAPI(title="Loan Checker API")


@app.post("/api/analyze")
async def analyze_contract(file: UploadFile = File(...)) -> dict[str, Any]:
    """Analyze a DOCX contract or extract visible terms from a contract image."""
    suffix = Path(file.filename or "contract.docx").suffix.lower()
    if suffix not in IMAGE_SUFFIXES | {".docx"}:
        raise HTTPException(status_code=400, detail="Upload a DOCX contract or a supported image")

    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(await file.read())
        if suffix == ".docx":
            extracted = extract_contract(temporary_path)
        else:
            extracted = await run_in_threadpool(extract_contract_image, temporary_path)
        loan = to_loan_input(extracted)
        monthly = extracted.get("relative_monthly_loan")
        if monthly:
            calculation = calculate_monthly_offer(Decimal(str(extracted["amount_received_baht"])), monthly)
        else:
            calculation = calculate_loan(loan)
        result = calculation.model_dump(mode="json")
        if extracted["repayment_schedule"] and loan.repayment_schedule and loan.repayment_schedule.complete:
            result["scheduled_repayment_baht"] = extracted["total_repayment_baht"]
        if extracted.get("stated_repayment_baht") is not None:
            result["stated_repayment_baht"] = extracted["stated_repayment_baht"]
        repayment = calculation.total_repayment_baht
        if repayment is None:
            extracted_repayment = result.get("scheduled_repayment_baht", result.get("stated_repayment_baht"))
            if extracted_repayment is not None:
                repayment = Decimal(str(extracted_repayment))
        verdict, review_required, reasons = assess_demo_risk(
            calculation, no_late_fee=extracted.get("no_late_fee_disclosed", False),
        )
        result["verdict"] = verdict
        result["review_required"] = review_required
        result["reasons"] = reasons + review_reasons(loan, calculation, repayment)
        return result
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail="Contract image OCR is unavailable") from error
    except (ValueError, KeyError, OSError, BadZipFile, ParseError) as error:
        raise HTTPException(status_code=422, detail=f"Could not extract contract: {error}") from error
    finally:
        if "temporary_path" in locals():
            temporary_path.unlink(missing_ok=True)


@app.post("/api/analyze-statement")
async def analyze_statement(file: UploadFile = File(...)) -> dict[str, Any]:
    """Accept a bank statement screenshot and return income/spending totals."""
    filename = file.filename or "statement.png"
    allowed = IMAGE_SUFFIXES | {".txt"}
    suffix = Path(filename).suffix.lower() or ".png"
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail="Upload a bank statement image")

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(await file.read())
        if suffix == ".txt":
            return extract_statement(temporary_path, ocr_text=temporary_path.read_text(encoding="utf-8"))
        return await run_in_threadpool(extract_statement, temporary_path)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail="Bank statement OCR is unavailable") from error
    except (ValueError, OSError) as error:
        raise HTTPException(status_code=422, detail="Could not read the bank statement file") from error
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
