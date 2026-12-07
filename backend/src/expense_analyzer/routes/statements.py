from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..analyze import analyze
from ..categories import CATEGORIES
from ..extract import extract_transactions
from ..ingest import parse_csv
from ..plan import compute_goal_timeline
from ..schemas import AnalyzeRequest, AnalyzeResponse, ExtractRequest, ExtractResponse, ParseResponse

router = APIRouter()

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
SAMPLE_PATH = DATA_DIR / "sample_statement.csv"


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/categories")
async def categories():
    return CATEGORIES


@router.get("/sample")
async def sample():
    if not SAMPLE_PATH.exists():
        raise HTTPException(status_code=404, detail="Sample file not found")
    return FileResponse(SAMPLE_PATH, media_type="text/csv", filename="sample_statement.csv")


@router.post("/statements/parse", response_model=ParseResponse)
async def parse_statement(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported in v1")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    return parse_csv(content)


@router.post("/statements/extract", response_model=ExtractResponse)
async def extract(req: ExtractRequest):
    # Privacy boundary: extract_transactions cleans descriptions and sends only id+cleaned_description to LLM.
    txs = [t for t in req.transactions if t.get("id") and t.get("description") is not None]
    try:
        extractions = await extract_transactions(txs, system_prompt=req.system_prompt)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return ExtractResponse(extractions=extractions)


@router.post("/statements/analyze", response_model=AnalyzeResponse)
async def analyze_statement(req: AnalyzeRequest):
    txs = [t.model_dump() for t in req.transactions]
    result = analyze(txs)
    if req.goal:
        # Budget figures are monthly, so compare against average monthly income, not period total.
        months = len(result.by_month)
        suggested_expense = sum(b.suggested_budget for b in result.budget)
        suggested_monthly = (
            (result.summary.income / months - suggested_expense)
            if result.summary.income > 0 and months > 0
            else None
        )
        result.goal_timeline = compute_goal_timeline(req.goal, txs, suggested_monthly)
    return result
