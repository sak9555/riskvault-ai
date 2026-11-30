"""Data loading. Uses the Kaggle 'Credit Risk Dataset' if present, otherwise generates
a realistic synthetic dataset with the same schema (plus a gender column for fairness audits)."""
import os
import numpy as np
import pandas as pd

KAGGLE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "credit_risk_dataset.csv")
TARGET = "loan_status"
GRADES = list("ABCDEFG")
INTENTS = ["VENTURE", "EDUCATION", "PERSONAL", "HOMEIMPROVEMENT", "MEDICAL", "DEBTCONSOLIDATION"]
HOME = ["RENT", "OWN", "MORTGAGE", "OTHER"]


def synthetic(n=30000, seed=7):
    r = np.random.default_rng(seed)
    age = np.clip(r.gamma(4, 5, n) + 18, 18, 75).astype(int)
    income = np.exp(r.normal(10.9, 0.55, n)).round(-2)
    emp = np.clip(r.gamma(2, 3, n), 0, 40).round()
    home = r.choice(HOME, n, p=[.45, .08, .45, .02])
    intent = r.choice(INTENTS, n)
    amt = np.clip(r.lognormal(9.1, .6, n), 500, 35000).round(-2)
    hist = np.clip(age - 18 - r.integers(0, 6, n), 2, 30)
    prior = r.choice(["Y", "N"], n, p=[.18, .82])
    gender = r.choice(["F", "M"], n)
    pti = amt / income
    # hidden "true" risk with non-linear effects (so tree models beat plain logistic regression)
    z = (-3.6 + 6.5 * pti + 14 * np.maximum(pti - .3, 0) ** 1.5
         + .9 * (prior == "Y") - .035 * np.minimum(emp, 12) - .000004 * income
         + .5 * (home == "RENT") - .6 * (home == "OWN") + .02 * np.maximum(28 - age, 0)
         + np.array([.3, -.1, .1, -.1, .25, .35])[[INTENTS.index(i) for i in intent]]
         + r.normal(0, .5, n))
    p = 1 / (1 + np.exp(-z))
    y = (r.random(n) < p).astype(int)
    gi = np.clip(((z + r.normal(0, .5, n) + 3) / 1.0).astype(int), 0, 6)
    grade = np.array(GRADES)[gi]
    rate = np.clip(6 + 2.2 * gi + r.normal(0, .8, n), 5.4, 23.2).round(2)
    df = pd.DataFrame(dict(person_age=age, person_income=income, person_home_ownership=home,
                           person_emp_length=emp, loan_intent=intent, loan_grade=grade,
                           loan_amnt=amt, loan_int_rate=rate, loan_percent_income=pti.round(3),
                           cb_person_default_on_file=prior, cb_person_cred_hist_length=hist,
                           person_gender=gender, loan_status=y))
    df.loc[r.random(n) < .03, "loan_int_rate"] = np.nan   # realistic missingness
    df.loc[r.random(n) < .03, "person_emp_length"] = np.nan
    return df


def load():
    if os.path.exists(KAGGLE_PATH):
        df = pd.read_csv(KAGGLE_PATH)
        df = df[(df.person_age < 100) & (df.person_emp_length.fillna(0) < 60)]   # known bad rows
        df["person_gender"] = "NA"
        return df.reset_index(drop=True)
    return synthetic()
