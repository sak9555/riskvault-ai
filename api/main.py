"""uvicorn api.main:app --reload   ->  http://localhost:8000/docs"""
from typing import Literal, Optional
from fastapi import FastAPI
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
from src.score import score_one, bundle
from src.rag import answer

app = FastAPI(title="RiskVault AI", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Applicant(BaseModel):
    person_age: int = Field(ge=18, le=100)
    person_income: float = Field(gt=0)
    person_emp_length: float = Field(ge=0, default=3)
    person_home_ownership: Literal["RENT", "OWN", "MORTGAGE", "OTHER"]
    loan_intent: Literal["VENTURE", "EDUCATION", "PERSONAL", "HOMEIMPROVEMENT", "MEDICAL", "DEBTCONSOLIDATION"]
    loan_grade: Literal["A", "B", "C", "D", "E", "F", "G"]
    loan_amnt: float = Field(gt=0)
    loan_int_rate: float = Field(ge=0, le=40)
    cb_person_default_on_file: Literal["Y", "N"]
    cb_person_cred_hist_length: int = Field(ge=0, default=5)


@app.get("/health")
def health():
    return {"status": "ok", "model_version": bundle()["version"]}


@app.post("/score")
def score(a: Applicant):
    return score_one(a.model_dump())


class AssistRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    applicant: Optional[Applicant] = None


@app.post("/assist")
def assist(req: AssistRequest):
    scored = score_one(req.applicant.model_dump()) if req.applicant else None
    out = answer(req.question, scored)
    out["scored"] = scored
    return out
