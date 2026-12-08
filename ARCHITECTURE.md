# Architecture

Local-first full-stack app: a React SPA talks to a FastAPI backend over HTTP. Analysis runs locally in pandas; the LLM (Groq) is used only for metadata extraction and grounded Q&A.

## Diagram

```text
┌───────────────────────────── Browser · localhost:5173 ─────────────────────────────┐
│  React 18 + Vite + TypeScript + Tailwind + Recharts                                 │
│                                                                                      │
│   UploadPanel ──▶  App.tsx  (parse → extract → review → analyze → ask → export)      │
│                      │  ▲                                                            │
│                      │  └── Review / edit ── TransactionTable                       │
│                      ├── StatementSummary                                            │
│                      ├── InsightsCharts        (category + monthly, Recharts)        │
│                      ├── RecurringUnusualPanel (recurring + unusual)                 │
│                      └── SavingsBudgetGoal     (budget + goal timeline)              │
│                                                                                      │
│   api/client.ts  ·  fetch · base URL · error normalization                          │
└──────────────────────────────────────┬───────────────────────────────────────────────┘
                                       │ HTTP/JSON  (CSV upload = multipart)
                                       ▼
┌──────────────────────────── FastAPI · 127.0.0.1:8000 ───────────────────────────────┐
│   /api/v1  ·  CORS allowed for :5173                                                │
│                                                                                      │
│   routes/statements.py                                                              │
│     POST /statements/parse   ──▶ ingest.py     header + column heuristics           │
│     POST /statements/extract ──▶ clean.py ──▶ extract.py    ◀── PRIVACY BOUNDARY    │
│     POST /statements/analyze ──▶ analyze.py + plan.py       (pandas, fully local)   │
│     POST /statements/ask     ──▶ llm_client.py              (aggregates only)       │
│     GET  /categories · /sample · /health                                            │
│                                                                                      │
│   in-memory SHA-256 cache (cleaned text → extraction)  ·  data/sample_statement.csv  │
└──────────────────────────────────────┬───────────────────────────────────────────────┘
                                       │ HTTPS · OpenAI-compatible
                                       ▼
                     ┌────────────────────────────────────┐
                     │  Groq API · openai/gpt-oss-120b    │
                     │  1) extract payee/channel/category │
                     │     ← cleaned descriptions only    │
                     │  2) answer question                │
                     │     ← aggregate summaries only     │
                     └────────────────────────────────────┘
```

## Mermaid

```mermaid
flowchart TB
  subgraph Browser["Browser · React + Vite + TS + Tailwind + Recharts"]
    Upload[UploadPanel<br/>CSV / sample]
    App[App.tsx<br/>parse → extract → review → analyze → ask → export]
    Table[TransactionTable<br/>human review / edit]
    Views[StatementSummary · InsightsCharts<br/>RecurringUnusualPanel · SavingsBudgetGoal]
    Client[api/client.ts<br/>fetch + error normalization]
    Upload --> App
    App --> Table
    Table --> App
    App --> Views
    App --> Client
  end

  subgraph API["FastAPI · /api/v1 · CORS :5173"]
    Routes[routes/statements.py]
    Ingest[ingest.py<br/>header + column heuristics]
    Clean[clean.py<br/>PRIVACY BOUNDARY]
    Extract[extract.py<br/>SHA-256 cache · validate · fallback]
    Analyze[analyze.py + plan.py<br/>summary · category · month<br/>recurring · unusual · budget · goal]
    Routes --> Ingest
    Routes --> Clean --> Extract
    Routes --> Analyze
  end

  Groq[(Groq API<br/>openai/gpt-oss-120b)]
  Sample[(data/sample_statement.csv)]

  Client -->|HTTP JSON / multipart| Routes
  Extract -->|cleaned descriptions only| Groq
  Routes -->|aggregates only on /ask| Groq
  Routes --> Sample
```

## Key points

- **One app, two trust zones.** The SPA and all analysis run locally. Only two payloads leave the machine, both to Groq.
- **Privacy boundary is a module.** `clean.py` strips amounts, balances, account/card numbers, dates and long refs before `extract.py` sends `{id, cleaned_description}`.
- **Analysis never calls the LLM.** `analyze.py` and `plan.py` are pandas-only; the LLM only extracts metadata and answers questions from computed aggregates.
- **No database.** Extraction results are cached in memory; the sample statement is read from `backend/data/`.


## diagram

flowchart TB
    subgraph FE["Frontend · React + TypeScript"]
        A["Upload & Review"]
        B["Summary · Charts · Budget"]
        C["Ask AI · Export"]
        A --> B --> C
    end

    subgraph BE["Backend · FastAPI"]
        D["REST API · /api/v1"]
        E["Parse & Clean"]
        F["Extract Transactions"]
        G["Analyze · Pandas"]
        H["Budget & Insights"]
        I["AI Client"]
        D --> E --> F --> G --> H
        D --> I
    end

    J["Groq API<br/>GPT-OSS-120B"]

    FE <-->|"HTTP / JSON"| D
    F -->|"Cleaned descriptions"| J
    I <-->|"Aggregate summaries"| J

    K["Privacy Boundary<br/>Raw statements stay local"]
    E -.-> K

    style FE fill:#e8f1ff,stroke:#3975c6,color:#15345c
    style BE fill:#e9f7ef,stroke:#369766,color:#174b31
    style J fill:#fff2df,stroke:#d99535,color:#68400c
    style K fill:#fff0f0,stroke:#d45a5a,color:#812d2d

