# Loan Checker

Loan Checker is a mobile-first web app for the TSIN x Codex Hackathon. It helps borrowers in Thailand understand a loan offer from a photo of the contract. The results show total repayment in Thai baht, the effective annual rate, a risk verdict with reasons, and options to explore. The interface supports Thai and English.

## Product brief

Loan Checker is the team's one-day prototype for Track 2, Financial Inclusion. It focuses on borrowers in Thailand who may encounter informal lenders or small loan offers with daily or monthly rates and separate service fees. The goal is to help people understand the cost and decide what to check before borrowing.

1. Let users photograph a contract, loan app screen, or LINE message from their phone.
2. Use Thai-capable OCR or a vision model to extract the principal, quoted rate and period, repayment term, fees, penalties, and lender name into validated structured data. Handle missing or unclear terms explicitly.
3. Calculate the total repayment in baht and effective annual rate in deterministic Python code. Use the quoted rate period and repayment terms, and account for fees. The vision model supplies extracted terms.
4. Show total repayment prominently, followed by a green, amber, or red verdict with a plain-language reason and options to explore. Keep the flow mobile-first and available in Thai and English.

## Planned checks and guidance

- Compare loan terms against the rules that apply to the lender and product. The brief calls out general lending, supervised nano-finance, and registered pico-finance. Keep thresholds in `backend/data/rules.json` and verify current limits, applicable fees, and licensing sources before using them in a verdict.
- Look up the lender's licence status and flag stacked fees or penalties that affect the cost. Treat an inconclusive lookup as unverified.
- Explore an affordability warning based on income and existing repayments, including cases where a new loan would pay off an old one.
- Research regulated alternatives from GSB, BAAC, and licensed providers. Verify availability and eligibility before displaying a programme, and show what documents a borrower would need.
- Possible follow-ons include a refinancing cost comparison, a message requesting a lower rate or hardship plan, and a shareable summary for a debt counsellor or relevant authority. Present results as informational guidance and avoid promising approval or savings.

## Team and demo

- Extraction owner defines and validates the vision output schema and handles unclear photos.
- Calculator and rules owner implements repayment calculations, product-specific checks, and verdicts.
- Frontend owner builds the mobile upload and results flow, the language toggle, and the sample fallback.
- Safer-options and content owner researches lenders and alternatives and writes plain-Thai explanations.
- Pitch and QA owner tests on real phones and prepares the demo, QR code, and backup recording. The demo plan calls for fictional examples of an informal loan, a loan-app offer, and a licensed pico-finance offer. The repo currently ships one fictional sample.

The brief's demo window is 11:30–17:30. Agree on the response schema first so frontend and backend can work in parallel against sample data. Test the upload-to-results flow on real phones before polishing the pitch. Share the deployed mobile site by URL or QR code. The demo only needs a browser.

## Repository layout

- `frontend/` is a Next.js App Router project using React, TypeScript, and CSS. `app/page.tsx` renders the main screen, `app/layout.tsx` defines the root layout, and `app/globals.css` contains the styles.
- `frontend/components/LoanChecker.tsx` handles file selection, language selection, loading, and errors. `LoanResults.tsx` renders the result for both demo and live analysis.
- `frontend/lib/api.ts` defines and validates the API response. `frontend/lib/i18n.ts` holds UI copy. Update both languages when changing user-facing labels or messages.
- `frontend/public/demo/` contains a fictional contract image and a saved response. **Try a sample** must work without FastAPI.
- `backend/` is reserved for the Python FastAPI service. The route, extraction, calculation, models, and options modules are currently placeholders. FastAPI will own document extraction, loan calculations, risk rules, and any provider credentials.

## Run and verify

From the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. For frontend changes, run `npm run build` from `frontend/` and check **Try a sample** in both languages.

## FastAPI integration

- Live uploads send a multipart `file` field to `POST /api/analyze`.
- Required response fields are `total_repayment_baht` and `effective_annual_rate_percent` as numbers, and `verdict` as `red`, `amber`, or `green`. The rate is expressed in percentage points, so `42.58` displays as `42.58%`.
- Optional `reasons` and `safer_options` are arrays of strings or localized entries with `en` and optional `th`. Coordinate response changes across the backend, `frontend/lib/api.ts`, and the sample JSON.
- For a separate FastAPI origin, copy `frontend/.env.example` to `frontend/.env.local`, set `NEXT_PUBLIC_API_BASE_URL`, restart Next.js, and configure FastAPI CORS for the frontend origin. The frontend uses its own origin when the variable is unset. Keep secrets on the backend.
