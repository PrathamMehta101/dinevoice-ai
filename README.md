# DineVoice AI

Browser-based AI voice receptionist for **The Kitchen**, a fictional Indian vegetarian restaurant in Mumbai.

## Project Structure

- `backend/` — FastAPI backend
- `frontend/` — React + Vite frontend
- `dinevoice_dataset/` — Restaurant CSV dataset

## Phase 1 Setup

### Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Health check: `GET http://127.0.0.1:8000/health`

### Frontend

```bash
cd frontend
npm install
npm run dev
```
