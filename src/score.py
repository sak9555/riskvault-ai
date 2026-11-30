"""Single scoring entry point shared by the API, tests and batch jobs."""
import os
import joblib
import pandas as pd
from .explain import reason_codes

ART = os.path.join(os.path.dirname(__file__), "..", "artifacts", "model.joblib")
_bundle = None


def bundle():
    global _bundle
    if _bundle is None:
        _bundle = joblib.load(ART)
    return _bundle


def bucket(p):
    return "LOW" if p < .10 else "MEDIUM" if p < .25 else "HIGH" if p < .45 else "VERY_HIGH"


def score_one(app: dict):
    b = bundle()
    row = pd.DataFrame([app])
    row["loan_percent_income"] = row.get("loan_percent_income", row.loan_amnt / row.person_income)
    p, reasons = reason_codes(b["model"], row, b["baseline"])
    return dict(default_probability=round(p, 4), risk_bucket=bucket(p),
                credit_score=int(300 + 550 * (1 - p)),
                decision="APPROVE" if p < b["cutoff"] else "DECLINE",
                cutoff=round(b["cutoff"], 2), top_reasons=reasons, model_version=b["version"])
