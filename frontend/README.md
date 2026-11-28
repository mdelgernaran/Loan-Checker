# Loan Checker frontend

From this directory, run `npm install` and `npm run dev`, then open http://localhost:3000.
Use the bottom navigation to switch between Home (`/`) and Scan (`/scan`). On the Scan page, **Try a sample** loads the fictional contract result from `public/demo/`.

For live uploads, copy `.env.example` to `.env.local`, set the FastAPI base URL, and restart Next.js. FastAPI needs to allow the frontend origin through CORS when they run on separate origins. The frontend sends a multipart `file` to `POST /api/analyze` and expects the response fields shown in `public/demo/sample-result.json`. The sample works while the backend is under development.

The photo flow has separate camera and image picker buttons. The camera button requests the rear camera on supported phones. The image picker accepts saved photos and screenshots. Both send the selected image through the same multipart API request.

Return both `en` and `th` in each `reasons` and `safer_options` entry for fully bilingual live results. The frontend also accepts plain strings and English-only entries for compatibility. It displays the available text when a Thai version is missing.

For each verdict, use `reasons` to explain the specific terms or borrower information that drove the rating and identify any important unknowns. Tie each reason to a concrete figure or fact where possible. The frontend displays these reasons directly under the rating summary.

### Bank statement integration

The Statements page sends a multipart `file` (image or PDF) to the proposed FastAPI endpoint `POST /api/bank-statements/analyze`. Use the same `NEXT_PUBLIC_API_BASE_URL` configuration as loan analysis. Return the closing balance in THB and the date it applies to. Optional bank and account holder names can be omitted if unavailable. Return an error if the balance, date, or currency cannot be verified.

```json
{
  "closing_balance_baht": 18000,
  "balance_as_of": "2026-11-25",
  "bank_name": "Example Bank",
  "account_holder": "Example Customer"
}
```

The user reviews the extracted data before applying it to Home and Profile. The frontend keeps the applied statement and profile name in memory during navigation. The sample works independently of the API.
