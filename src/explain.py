"""Model-agnostic reason codes via occlusion: replace one feature at a time with the
training baseline and measure how the predicted default probability moves."""
import pandas as pd
from .features import NUM, CAT, engineer


def baseline_from(df_raw):
    e = engineer(df_raw)
    return {**{c: float(e[c].median()) for c in NUM}, **{c: e[c].mode()[0] for c in CAT}}


def reason_codes(model, raw_row: pd.DataFrame, baseline: dict, top=4):
    base_p = float(model.predict_proba(engineer(raw_row))[:, 1][0])
    rows = []
    # occlude the raw inputs (engineered columns follow automatically)
    for c in ["person_age", "person_income", "person_emp_length", "loan_amnt", "loan_int_rate",
              "loan_percent_income", "cb_person_cred_hist_length", "person_home_ownership",
              "loan_intent", "loan_grade", "cb_person_default_on_file"]:
        r2 = raw_row.copy(); r2[c] = baseline[c]
        if c in ("loan_amnt", "person_income"):
            r2["loan_percent_income"] = r2.loan_amnt / r2.person_income
        delta = base_p - float(model.predict_proba(engineer(r2))[:, 1][0])
        rows.append((c, round(delta, 4)))
    rows.sort(key=lambda t: -abs(t[1]))
    return base_p, [{"feature": f, "impact_pp": round(d * 100, 2),
                     "direction": "raises risk" if d > 0 else "lowers risk"} for f, d in rows[:top]]
