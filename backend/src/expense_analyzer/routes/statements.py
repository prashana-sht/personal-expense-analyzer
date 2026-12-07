from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from openai import OpenAIError

from ..analyze import analyze
from ..categories import CATEGORIES
from ..extract import extract_transactions
from ..ingest import parse_csv
from ..llm_client import LLMClient
from ..plan import compute_goal_timeline
from ..schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    AskRequest,
    AskResponse,
    ExtractRequest,
    ExtractResponse,
    ParseResponse,
)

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


@router.post("/statements/ask", response_model=AskResponse)
async def ask_about_analysis(req: AskRequest):
    llm = LLMClient()
    prompt = (
        "Answer the user's question using only the provided computed financial summaries. "
        "Never invent or recalculate unavailable values. For totals, repeat the supplied values "
        "exactly. If the summaries do not contain the answer, say so. Return JSON with one key: "
        '"answer" (string).'
    )
    data = {
        "question": req.question,
        "currency": req.currency,
        "analysis": {
            "summary": req.analysis.summary.model_dump(),
            "by_category": [item.model_dump() for item in req.analysis.by_category],
            "by_month": [item.model_dump() for item in req.analysis.by_month],
            "budget": [item.model_dump() for item in req.analysis.budget],
            "goal_timeline": (
                req.analysis.goal_timeline.model_dump()
                if req.analysis.goal_timeline is not None
                else None
            ),
        },
    }
    try:
        result = await llm.chat_json(prompt, json.dumps(data, ensure_ascii=False))
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"Groq request failed: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="Groq returned invalid JSON") from exc
    answer = result.get("answer") if isinstance(result, dict) else None
    if not isinstance(answer, str) or not answer.strip():
        raise HTTPException(status_code=502, detail="LLM returned no usable answer")
    return AskResponse(answer=answer.strip())
