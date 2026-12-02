import numpy as np, pandas as pd
from src.data import synthetic
from src.monitor import drift_report, psi
from src.score import score_one

APP = dict(person_age=28, person_income=45000, person_emp_length=3, person_home_ownership="RENT",
           loan_intent="PERSONAL", loan_grade="C", loan_amnt=12000, loan_int_rate=13.5,
           cb_person_default_on_file="N", cb_person_cred_hist_length=4)

def test_psi_zero_for_same_distribution():
    x = np.random.default_rng(0).normal(size=5000)
    assert psi(x, x) < 1e-3

def test_drift_detects_shift():
    a, b = synthetic(5000, 1), synthetic(5000, 2)
    b["person_income"] *= 0.5
    rep = drift_report(a, b).set_index("feature")
    assert rep.loc["person_income", "status"] == "RETRAIN"

def test_score_monotonic_in_risk():
    safe = score_one({**APP, "loan_amnt": 2000, "person_income": 120000})
    risky = score_one({**APP, "loan_amnt": 30000, "person_income": 25000, "cb_person_default_on_file": "Y"})
    assert risky["default_probability"] > safe["default_probability"]
    assert safe["decision"] == "APPROVE" and risky["decision"] == "DECLINE"


def test_rag_retrieves_policy():
    from src.rag import retrieve, answer
    assert retrieve("maximum loan to income ratio")[0]["title"].startswith("Debt-to-income")
    assert "How to improve a declined application" in answer("how can I improve a declined application")["sources"]


def test_rag_explains_decline():
    from src.rag import answer
    risky = score_one({**APP, "loan_amnt": 30000, "person_income": 25000, "cb_person_default_on_file": "Y"})
    out = answer("why was this declined?", risky)
    assert "declined" in out["answer"] and out["sources"]
