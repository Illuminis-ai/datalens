# DataLens — Data Quality Analyzer

A single-page web application that enables private equity firms to evaluate the quality of their data assets. Upload CSV/Excel files, run an AI-powered analysis, and receive a visual dashboard of data quality scores, anomalies, and category-level breakdowns.

## Quick Start

```bash
# From the datalens/ directory:

# 1. Set up Python virtual environment
cd backend
python -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cd ..

# 2. Install frontend + root dependencies
npm install
cd frontend && npm install && cd ..

# 3. Start both servers
npm start
```

The frontend runs at **http://localhost:5173** and the API at **http://localhost:8000**.

## Manual Start (separate terminals)

### Backend
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm run dev
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React (Vite) + Tailwind CSS |
| Backend | Python FastAPI |
| Charts | Recharts |
| File Parsing | pandas + openpyxl |
