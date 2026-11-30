import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

NUM = ["person_age", "person_income", "person_emp_length", "loan_amnt", "loan_int_rate",
       "loan_percent_income", "cb_person_cred_hist_length", "income_after_payment", "rate_x_pti"]
CAT = ["person_home_ownership", "loan_intent", "loan_grade", "cb_person_default_on_file"]


def engineer(df):
    d = df.copy()
    d["income_after_payment"] = d.person_income - d.loan_amnt * (1 + d.loan_int_rate.fillna(11) / 100) / 3
    d["rate_x_pti"] = d.loan_int_rate.fillna(11) * d.loan_percent_income
    return d[NUM + CAT]


def preprocessor():
    return ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), NUM),
        ("cat", Pipeline([("i", SimpleImputer(strategy="most_frequent")),
                          ("o", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), CAT)])


class WoE(BaseEstimator, TransformerMixin):
    """Weight-of-Evidence encoder -> classic bank scorecard (interpretable, regulator friendly)."""
    def __init__(self, bins=8):
        self.bins = bins

    def fit(self, X, y):
        X = pd.DataFrame(X).reset_index(drop=True); y = np.asarray(y)
        self.maps_, self.edges_, self.iv_ = {}, {}, {}
        g, b = (y == 0).sum(), (y == 1).sum()
        for c in X.columns:
            if c in CAT:
                key = X[c].fillna("NA").astype(str)
            else:
                e = np.unique(np.nanquantile(X[c], np.linspace(0, 1, self.bins + 1)[1:-1]))
                self.edges_[c] = e
                key = pd.Series(np.digitize(X[c].fillna(X[c].median()), e), index=X.index)
            t = pd.crosstab(key, y).reindex(columns=[0, 1], fill_value=0) + .5
            woe = np.log((t[0] / g) / (t[1] / b))
            self.maps_[c] = woe.to_dict()
            self.iv_[c] = float(((t[0] / g - t[1] / b) * woe).sum())
        self.med_ = X[[c for c in X.columns if c not in CAT]].median().to_dict()
        return self

    def transform(self, X):
        X = pd.DataFrame(X).reset_index(drop=True); out = {}
        for c in X.columns:
            if c in CAT:
                key = X[c].fillna("NA").astype(str)
            else:
                key = pd.Series(np.digitize(X[c].fillna(self.med_[c]), self.edges_[c]))
            out[c] = key.map(self.maps_[c]).fillna(0.0).values
        return pd.DataFrame(out)
