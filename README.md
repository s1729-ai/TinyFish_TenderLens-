# TenderLens — AI Procurement Intelligence & Tender Analysis Platform

**Tagline:** *From Tender Discovery to Intelligent Procurement Decisions.*

TenderLens is an enterprise procurement intelligence platform powered by the **TinyFish Web Agent API**, **FastAPI**, **MongoDB Atlas (PyMongo)**, **Gemini AI**, and **React + TypeScript**.

---

## Architecture Overview

- **Frontend (`frontend/`)**: React 19, TypeScript, Vite, Tailwind CSS v4, Lucide React, Recharts, Framer Motion.
- **Backend (`backend/`)**: FastAPI, Pydantic v2, PyMongo, PyMuPDF + pdfplumber, `google-genai`, `httpx` (async SSE streaming).
- **TinyFish Service (`backend/app/services/tinyfish_service.py`)**: Wraps official `https://agent.tinyfish.ai/v1/automation/run-sse`, `/v1/runs/{run_id}`, and `/v1/runs/{run_id}/cancel` endpoints using `X-API-Key` exclusively on the backend, with real-time SSE forwarding via `/api/agents/{run_id}/stream`.

---

## Quick Start

### 1. Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

Configure `backend/.env` (see `backend/.env.example`):
- `TINYFISH_API_KEY`: Your TinyFish Web Agent API key (`X-API-Key`).
- `GEMINI_API_KEY`: Optional Google Gemini API key (uses structured deterministic extraction when omitted).
- `MONGODB_URI`: MongoDB Atlas connection string (uses local JSON fallback store when omitted).

Start FastAPI:
```bash
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## 5-Minute Live Demo Flow

1. **Dashboard (`/dashboard`)**: View KPI widgets, category/state/compliance charts, and recent TinyFish runs.
2. **Tender Discovery (`/discover`)**: Search *"Find open IT infrastructure tenders in Uttar Pradesh with a budget above ₹10 lakh."* and click **Run TinyFish Agent** to watch live SSE browser steps and optional `streaming_url` browser view.
3. **Tender Details & PDF Analysis (`/analyzer` or `/tenders/:id`)**: Upload a tender PDF (or click **Analyze Sample UP RFP PDF**) to extract structured fields and **Critical Requirements** with page citations.
4. **Vendor Intelligence (`/vendors`)**: Enter a vendor name and official website to run TinyFish public web research with **verified / reported / unverified** evidence badges.
5. **Compliance Checker (`/compliance`)**: Compare tender requirements vs. vendor evidence across `Compliant`, `Needs Review`, `Missing Evidence`, and `Non-Compliant`.
6. **Tender Comparison & Monitoring (`/compare`, `/monitoring`)**: Compare shortlisted tenders side-by-side and monitor deadlines and portal updates.
