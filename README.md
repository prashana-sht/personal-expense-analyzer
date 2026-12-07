# Personal Expense Analyzer

Local full-stack app for analyzing personal expense CSV statements.

- **Backend** (`backend/`): FastAPI. Parses the statement header and transaction table, uses Groq to extract payee/channel/category from cleaned descriptions, computes insights locally, and can answer questions using aggregate summaries.
- **Frontend** (`frontend/`): React + Vite + TypeScript + Tailwind + Recharts. Upload, review extracted rows, view charts, budget, and savings-goal timeline.

## Layout

```text
personal-expense-analyzer/
  .env.example
  backend/
    pyproject.toml
    data/sample_statement.csv
    src/expense_analyzer/
      main.py, config.py, schemas.py, categories.py
      ingest.py            # parse header + transaction table
      clean.py             # privacy boundary for LLM payload
      llm_client.py, extract.py
      analyze.py, plan.py
      routes/statements.py
    tests/
  frontend/
    src/
      api/client.ts
      components/*
      App.tsx
```

## 1. Backend

Requirements: Python 3.10+.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip setuptools
pip install -e '.[dev]'
cp ../.env.example .env      # set GROQ_API_KEY for live extraction
uvicorn expense_analyzer.main:app --reload --host 127.0.0.1 --port 8000
```

API base: `http://127.0.0.1:8000/api/v1` · Swagger: `http://127.0.0.1:8000/docs`

Set `GROQ_API_KEY` in `.env` for metadata extraction. Without it, extraction returns a configuration error; parsing and analysis still work.

### Endpoints

- `GET /health`, `GET /categories`, `GET /sample`
- `POST /statements/parse` - CSV upload -> header + transactions + warnings
- `POST /statements/extract` - `{transactions:[{id,description}]}` -> payee/channel/category
- `POST /statements/analyze` - reviewed transactions + optional goal -> insights/plan
- `POST /statements/ask` - a question + computed summaries -> grounded answer

### Tests

```bash
cd backend
PYTHONPATH=src pytest -q
```

## 2. Frontend

Requirements: Node 18+.

```bash
cd frontend
npm install
cp .env.example .env         # optional; defaults to http://127.0.0.1:8000/api/v1
npm run dev
```

Open `http://localhost:5173`.

Flow: upload CSV (or **Use sample data**) -> automatic extraction -> review/edit payee, channel, category -> **Analyze spending** -> charts, recurring/unusual, budget, goal timeline -> **Export CSV**.

Production build: `npm run build` (outputs `frontend/dist/`).

## Privacy

`backend/src/expense_analyzer/clean.py` strips amounts, balances, account/card-like numbers, long refs, and dates. Metadata extraction sends only `{id, cleaned_description}` to Groq. When asking a question, the app sends aggregate totals and category/month summaries; it does not send individual transactions or descriptions for Q&A.

## Notes

- CSV only in v1. Real bank formats may need an ingest adapter in `ingest.py`.
- Extraction batches all rows in one request; for very large statements, batch further.
- Recurring/unusual detection is heuristic and always shows a reason label.
