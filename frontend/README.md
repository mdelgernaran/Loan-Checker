# Loan Checker frontend

Run FastAPI from the repository root in one terminal.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --port 8000
```

Run Next.js in another terminal.

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. Next.js forwards both API routes to FastAPI at `http://127.0.0.1:8000` by default. For a different backend address, copy `.env.example` to `.env.local`, set `FASTAPI_BASE_URL`, and restart Next.js. Set that variable at build time for production. Devices accessing the Next.js app send requests to the same origin as the frontend.

## Scan and statement flows

- **Scan** sends a DOCX contract as multipart `file` to `POST /api/analyze`. Use the repository's `thai contract filled example.docx` to try the live flow. The response may contain a scheduled repayment total, calculated figures serialized as decimal strings, and an unassessed verdict.
- **Statements** sends an image (PNG, JPG, JPEG, WEBP, BMP) or plain text as multipart `file` to `POST /api/analyze-statement`. Image scans require Tesseract on the backend machine. Install the English and Thai language data for bilingual OCR. The existing backend extracts income, spending, and net change. Those totals can be saved to Profile during the current browser session.
- Home recalculates the repayment ring when a confirmed closing balance and date are available. Those fields are optional in the frontend, and the current statement extractor does not supply them. After saving a live statement without a balance, Home shows the balance as unavailable.
- **Try a sample** on either page runs independently of FastAPI. The statement sample includes a balance so the Home ring can be demonstrated.

The frontend renders reasons and warnings provided by FastAPI. Bilingual entries can supply `en` and `th` text. Plain strings are shown as returned.
