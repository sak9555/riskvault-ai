"""Tiny RAG: TF-IDF retrieval over the credit policy, answers grounded in retrieved passages
and (optionally) the model's reason codes. No API key needed; an LLM can be plugged in later."""
import os, re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

POLICY = os.path.join(os.path.dirname(__file__), "..", "policy", "credit_policy.md")
FEATURE_TEXT = {
    "loan_grade": "loan grades", "loan_percent_income": "debt-to-income payment burden",
    "loan_amnt": "interest rate and loan size", "loan_int_rate": "interest rate and loan size",
    "person_income": "debt-to-income payment burden", "cb_person_default_on_file": "prior defaults",
    "cb_person_cred_hist_length": "credit history and employment", "person_emp_length": "credit history and employment",
    "person_age": "credit history and employment", "person_home_ownership": "credit history and employment",
    "loan_intent": "interest rate and loan size"}
NAME = {"loan_grade": "loan grade", "loan_percent_income": "loan-to-income ratio", "loan_amnt": "loan amount",
        "loan_int_rate": "interest rate", "person_income": "income", "cb_person_default_on_file": "prior default",
        "cb_person_cred_hist_length": "credit history length", "person_emp_length": "employment length",
        "person_age": "age", "person_home_ownership": "home ownership", "loan_intent": "loan purpose"}


def _chunks():
    txt = open(POLICY, encoding="utf-8").read()
    out = []
    for p in re.split(r"\n## ", txt)[1:]:
        title, _, body = p.partition("\n")
        out.append({"title": title.strip(), "text": body.strip()})
    return out


_CH = _chunks()
_DOCS = [c["title"] + " " + c["text"] for c in _CH]
_VEC = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit(_DOCS)
_MAT = _VEC.transform(_DOCS)


def retrieve(query, k=2, min_score=0.05):
    s = cosine_similarity(_VEC.transform([query]), _MAT)[0]
    return [dict(_CH[i], score=round(float(s[i]), 3)) for i in s.argsort()[::-1][:k] if s[i] >= min_score]


def answer(question, scored=None):
    """scored = output of score_one() for the applicant, or None for a pure policy question."""
    q = question
    if scored:
        q += " " + " ".join(FEATURE_TEXT.get(r["feature"], "") for r in scored["top_reasons"] if r["impact_pp"] > 0)
        q += " " + scored["risk_bucket"]
    hits = retrieve(q, k=2)
    lines = []
    if scored:
        up = [NAME.get(r["feature"], r["feature"]) for r in scored["top_reasons"] if r["impact_pp"] > 0]
        dn = [NAME.get(r["feature"], r["feature"]) for r in scored["top_reasons"] if r["impact_pp"] < 0]
        p, c = scored["default_probability"] * 100, scored["cutoff"] * 100
        verb, rel = ("declined", "above") if scored["decision"] == "DECLINE" else ("approved", "below")
        lines.append(f"This applicant is {verb}: predicted default probability {p:.1f}% is {rel} the {c:.0f}% cutoff ({scored['risk_bucket'].replace('_', ' ')} risk).")
        if up: lines.append("Main factors raising risk: " + ", ".join(up) + ".")
        if dn: lines.append("Factors lowering risk: " + ", ".join(dn) + ".")
    if hits:
        lines.append("Relevant policy: " + " ".join(f"[{h['title']}] {h['text']}" for h in hits))
    else:
        lines.append("I could not find anything in the credit policy about that. Try asking about loan-to-income limits, grades, the cutoff, fairness or how to improve an application.")
    return {"answer": "\n\n".join(lines), "sources": [h["title"] for h in hits]}
