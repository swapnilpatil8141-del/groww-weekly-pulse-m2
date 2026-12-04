import logging
import json
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .ingestion import parse_reviews_csv
from .intelligence import analyze_reviews
from .generation import generate_pulse, generate_explainer
from .mcp_client import preview_actions, execute_actions

ROOT = Path(__file__).resolve().parents[2]
SOURCES = json.loads((ROOT/"data"/"sources.json").read_text(encoding="utf-8"))
app = FastAPI(title="Groww Weekly Pulse & Fee Intelligence",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

class AnalysisBody(BaseModel):
    reviews:list[dict]
class OutputBody(BaseModel):
    intelligence:dict
class ActionBody(BaseModel):
    approved:bool=False
    intelligence:dict
    pulse:dict
    explainer:dict
    recipient_email:str=""

@app.get("/api/health")
def health(): return {"status":"ok"}

@app.post("/api/reviews/upload")
async def upload(file:UploadFile=File(...)):
    if not file.filename.lower().endswith(".csv"): raise HTTPException(400,"Upload a CSV file.")
    raw=await file.read()
    if len(raw)>5*1024*1024: raise HTTPException(400,"CSV exceeds 5 MB.")
    try: return parse_reviews_csv(raw)
    except ValueError as e: raise HTTPException(400,str(e))

@app.post("/api/intelligence")
def intelligence(body:AnalysisBody):
    try: return analyze_reviews(body.reviews)
    except ValueError as e: raise HTTPException(400,str(e))

@app.post("/api/outputs")
def outputs(body:OutputBody):
    intel=body.intelligence
    return {"pulse":generate_pulse(intel),"explainer":generate_explainer(intel.get("identified_fee_issue"),SOURCES)}

@app.post("/api/mcp/preview")
async def preview(body:ActionBody):
    return await preview_actions(body.intelligence,body.pulse,body.explainer,body.recipient_email)

@app.post("/api/mcp/execute")
async def execute(body:ActionBody):
    if body.approved is not True: raise HTTPException(403,"Explicit approval is required.")
    queued=await preview_actions(body.intelligence,body.pulse,body.explainer,body.recipient_email)
    try: return await execute_actions(queued["queued_actions"])
    except Exception as e:
        logging.exception("MCP execution failed")
        raise HTTPException(
            status_code=500,
            detail=f"MCP execution failed: {repr(e)}"
        )