# Loan Checker frontend

From this directory, run `npm install` and `npm run dev`, then open http://localhost:3000.
**Try a sample** loads the fictional contract result from `public/demo/`.

For live uploads, copy `.env.example` to `.env.local`, set the FastAPI base URL, and restart Next.js. FastAPI needs to allow the frontend origin through CORS when they run on separate origins. The frontend sends a multipart `file` to `POST /api/analyze` and expects the response fields shown in `public/demo/sample-result.json`. The sample works while the backend is under development.
