# ASSIST OS v3.0

Local-first agentic AI operating system with a FastAPI backend, static admin/frontend views, multi-model routing, memory, connector, telemetry, workflow, and fine-tuning modules.

## Structure

- `backend/` - FastAPI application and Python service modules.
- `frontend/` - Static user and admin HTML/CSS interface.

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn src.main:app --reload
```

## Frontend

Open `frontend/index.html` in a browser, or serve the folder with any static file server.

## Configuration

Use `backend/.env.example` as the template for local configuration. Real `.env` files, local vector stores, training data, model outputs, virtual environments, and caches are intentionally ignored by Git.
