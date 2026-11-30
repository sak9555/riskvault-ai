"""Drift monitoring: Population Stability Index per feature (train vs new applications).
PSI < 0.1 stable | 0.1-0.25 watch | > 0.25 retrain.  python -m src.monitor new_data.csv"""
import sys, os
import numpy as np
import pandas as pd
from .features import engineer, NUM, CAT


def psi(ref, new, bins=10):
    ref, new = pd.Series(ref).dropna(), pd.Series(new).dropna()
    e = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    e[0], e[-1] = -np.inf, np.inf
    a = np.histogram(ref, e)[0] / len(ref) + 1e-4
    b = np.histogram(new, e)[0] / len(new) + 1e-4
    return float(np.sum((b - a) * np.log(b / a)))


def psi_cat(ref, new):
    cats = set(ref.dropna()) | set(new.dropna())
    a = ref.value_counts(normalize=True).reindex(cats).fillna(0) + 1e-4
    b = new.value_counts(normalize=True).reindex(cats).fillna(0) + 1e-4
    return float(((b - a) * np.log(b / a)).sum())


def drift_report(ref_raw, new_raw):
    r, n = engineer(ref_raw), engineer(new_raw)
    rows = [(c, psi(r[c], n[c])) for c in NUM] + [(c, psi_cat(r[c], n[c])) for c in CAT]
    out = pd.DataFrame(rows, columns=["feature", "psi"]).sort_values("psi", ascending=False)
    out["status"] = pd.cut(out.psi, [-1, .1, .25, 99], labels=["stable", "watch", "RETRAIN"])
    return out


if __name__ == "__main__":
    art = os.path.join(os.path.dirname(__file__), "..", "artifacts")
    ref = pd.read_csv(f"{art}/train_ref.csv") if os.path.exists(f"{art}/train_ref.csv") else pd.read_parquet(f"{art}/train_ref.parquet")
    rep = drift_report(ref, pd.read_csv(sys.argv[1]))
    print(rep.to_string(index=False))
    if (rep.status == "RETRAIN").any():
        sys.exit(2)   # non-zero exit lets Airflow/CI trigger retraining
