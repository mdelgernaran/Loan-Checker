from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.options import check_lender, get_safer_options

app = FastAPI(title="Loan Checker")


@app.get("/api/sample")
def sample_offer():
    lender_check = check_lender("ผู้ให้กู้ตัวอย่าง")
    return {
        "terms": {"principal_thb": 10000, "interest_thb": 1000, "fees_thb": 500},
        "cost": {"total_repaid_thb": 11500},
        "verdict": "ตรวจสอบเพิ่มเติม",
        "flags": ["ข้อเสนอนี้มีค่าธรรมเนียม 500 บาท และยังยืนยันผู้ให้กู้ไม่ได้"],
        "lender_check": lender_check,
        "safer_options": get_safer_options(lender_check),
    }


frontend = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
