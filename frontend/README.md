# Loan Checker frontend

From this directory, run `npm install` and `npm run dev`, then open http://localhost:3000.
Use the bottom navigation to switch between Home (`/`) and Scan (`/scan`). On the Scan page, **Try a sample** loads the fictional contract result from `public/demo/`.

For live uploads, copy `.env.example` to `.env.local`, set the FastAPI base URL, and restart Next.js. FastAPI needs to allow the frontend origin through CORS when they run on separate origins. The frontend sends a multipart `file` to `POST /api/analyze` and expects the response fields shown in `public/demo/sample-result.json`. The sample works while the backend is under development.

The photo flow has separate camera and image picker buttons. The camera button requests the rear camera on supported phones. The image picker accepts saved photos and screenshots. Both send the selected image through the same multipart API request.

Return both `en` and `th` in each `reasons` and `safer_options` entry for fully bilingual live results. The frontend also accepts plain strings and English-only entries for compatibility. It displays the available text when a Thai version is missing.

For each verdict, use `reasons` to explain the specific terms or borrower information that drove the rating and identify any important unknowns. Tie each reason to a concrete figure or fact where possible. The frontend displays these reasons directly under the rating summary.
