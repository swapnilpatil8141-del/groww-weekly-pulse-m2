# Groww Weekly Pulse & Fee Intelligence — Milestone 2

Standalone React + FastAPI prototype for evidence-led Groww Mutual Fund review analysis.

## Workflow
1. Upload a UTF-8 CSV covering a consistent 8–12 week window.
2. Validate and normalize reviews.
3. Identify up to five themes, rank the top three and preserve three verbatim quotes.
4. Detect recurring fee confusion only when at least two uploaded reviews support it.
5. Generate a weekly pulse capped at 250 words and a neutral fee explainer capped at six bullets.
6. Preview the exact MCP actions and require explicit approval.
7. Append to a local Notes Markdown file and create a local `.eml` draft. Email is never sent.

## Architecture
- `frontend/`: React + Vite UI.
- `backend/app/`: FastAPI, CSV ingestion, review intelligence and output generation.
- `mcp_server/`: MCP stdio server with two tools.
- `data/`: source registry and explicitly synthetic sample CSV.
- `outputs/`: generated local artifacts.

## Setup
Run these commands from the repository root.

Create and activate the Python environment (Windows PowerShell):
```powershell
py -3.12 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

### Start the backend
In a terminal with the virtual environment activated:
```powershell
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Health check: `http://127.0.0.1:8000/api/health`

### Start the frontend
Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open the Vite URL printed in the terminal (normally `http://localhost:5173`).

### Run tests
From the repository root, with the virtual environment activated:
```powershell
cd backend
python -m pytest -q
```

## CSV columns
Required: `date`, `text` (or `review`). Optional: `source`, `rating`, `author`, `app_version`, `id`.

## Data integrity
- `groww_reviews_sample_synthetic.csv` is synthetic and must never be described as real customer feedback.
- Uploaded quotes are preserved verbatim.
- Theme matching is a transparent keyword-based multi-label baseline, not semantic AI. Human review is required.
- The app will not assert a recurring fee issue unless at least two uploaded reviews match fee-related terms.
- Source URLs are references, not proof of current legal/regulatory applicability. Verify the official source documents before using the explainer externally.

## Current integration boundary
The MCP server writes a local Notes file and `.eml` draft. Google Docs and Gmail live API sync are not connected in this starter; configure OAuth, scopes and target resources before adding them. Email sending is deliberately not implemented.
