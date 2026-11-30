"""RiskVault AI training pipeline.
python -m src.train
Trains WoE scorecard + RandomForest + XGBoost, calibrates the best, picks a PROFIT-optimal
approval cutoff, audits fairness and explains the model. Artifacts -> artifacts/"""
import json, os
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .data import load, TARGET
from .features import engineer, preprocessor, WoE
from .explain import baseline_from

OUT = os.path.join(os.path.dirname(__file__), "..", "artifacts")
LGD, TERM_YEARS = 0.60, 3


def ks(y, p):
    fpr, tpr, _ = roc_curve(y, p)
    return float(np.max(tpr - fpr))


def profit(df, p, t):
    ok = p < t
    interest = df.loan_amnt * df.loan_int_rate.fillna(11) / 100 * TERM_YEARS
    pnl = np.where(df[TARGET] == 1, -LGD * df.loan_amnt, interest)
    return float(pnl[ok].sum())


def make_models():
    m = {"WoE Scorecard (LogReg)": Pipeline([("w", WoE()), ("m", LogisticRegression(max_iter=1000))]),
         "Random Forest": Pipeline([("p", preprocessor()), ("m", RandomForestClassifier(
             400, min_samples_leaf=20, n_jobs=-1, random_state=0))])}
    try:
        from xgboost import XGBClassifier
        gb = XGBClassifier(n_estimators=400, max_depth=4, learning_rate=.05, subsample=.8,
                           colsample_bytree=.8, eval_metric="logloss", n_jobs=-1, random_state=0)
        name = "XGBoost"
    except ImportError:
        gb, name = HistGradientBoostingClassifier(max_depth=4, learning_rate=.05, random_state=0), "GradientBoosting (xgboost not installed)"
    m[name] = Pipeline([("p", preprocessor()), ("m", gb)])
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    df = load()
    tr, te = train_test_split(df, test_size=.2, stratify=df[TARGET], random_state=1)
    tr, va = train_test_split(tr, test_size=.2, stratify=tr[TARGET], random_state=2)
    Xtr, Xva, Xte = engineer(tr), engineer(va), engineer(te)
    print(f"rows={len(df)} default_rate={df[TARGET].mean():.3f}")

    res, fitted = {}, {}
    for n, mdl in make_models().items():
        mdl.fit(Xtr, tr[TARGET]); p = mdl.predict_proba(Xva)[:, 1]
        res[n] = dict(AUC=roc_auc_score(va[TARGET], p), PR_AUC=average_precision_score(va[TARGET], p),
                      KS=ks(va[TARGET], p), Brier=brier_score_loss(va[TARGET], p))
        fitted[n] = mdl
    print(pd.DataFrame(res).T.round(4))
    best = max(res, key=lambda k: res[k]["AUC"])

    # ---- calibration: "20% risk" must mean ~20% ----
    raw_model = fitted[best]
    cal = CalibratedClassifierCV(make_models()[best], method="isotonic", cv=5).fit(Xtr, tr[TARGET])
    p_raw, p_cal = raw_model.predict_proba(Xte)[:, 1], cal.predict_proba(Xte)[:, 1]

    # ---- profit-optimal cutoff chosen on validation, reported on test ----
    ts = np.arange(.05, .80, .01); pv = cal.predict_proba(Xva)[:, 1]
    t_star = float(ts[int(np.argmax([profit(va, pv, t) for t in ts]))])
    base_policy = profit(te, p_cal, 1.01)       # approve everyone
    opt_policy = profit(te, p_cal, t_star)
    appr = p_cal < t_star
    metrics = dict(best_model=best, validation=res, test_AUC=roc_auc_score(te[TARGET], p_cal),
                   test_KS=ks(te[TARGET], p_cal), brier_raw=brier_score_loss(te[TARGET], p_raw),
                   brier_calibrated=brier_score_loss(te[TARGET], p_cal), cutoff=t_star,
                   approval_rate=float(appr.mean()),
                   default_rate_approved=float(te[TARGET][appr].mean()),
                   profit_approve_all=base_policy, profit_optimal=opt_policy,
                   profit_uplift_usd=opt_policy - base_policy)
    # ---- fairness audit (gender not used as feature; age band as protected proxy) ----
    te = te.assign(p=p_cal, approved=appr, band=pd.cut(te.person_age, [0, 25, 35, 50, 120],
                                                     labels=["<=25", "26-35", "36-50", "50+"]))
    rows = []
    for col in ["person_gender", "band"]:
        for g, s in te.groupby(col, observed=True):
            if s[TARGET].nunique() < 2: continue
            rows.append(dict(attribute=col, group=g, n=len(s), approval_rate=s.approved.mean(),
                             default_rate_approved=s[TARGET][s.approved].mean(),
                             auc=roc_auc_score(s[TARGET], s.p)))
    fair = pd.DataFrame(rows)
    fair["disparate_impact"] = fair.approval_rate / fair.groupby("attribute").approval_rate.transform("max")
    fair["passes_4_5_rule"] = fair.disparate_impact >= .8
    fair.round(4).to_csv(f"{OUT}/fairness.csv", index=False); print(fair.round(3))

    # ---- explainability: SHAP if available, else permutation importance ----
    try:
        import shap
        pipe = raw_model; Xs = pipe[:-1].transform(Xte.sample(1000, random_state=0))
        names = pipe[:-1].get_feature_names_out()
        sv = shap.TreeExplainer(pipe[-1]).shap_values(Xs)
        sv = sv[1] if isinstance(sv, list) else sv
        shap.summary_plot(sv, Xs, feature_names=names, show=False); plt.tight_layout()
        plt.savefig(f"{OUT}/shap_summary.png", dpi=130); plt.close()
        imp_note = "shap_summary.png"
    except Exception as e:
        pi = permutation_importance(raw_model, Xte.iloc[:2000], te[TARGET].iloc[:2000], n_repeats=5,
                                    scoring="roc_auc", random_state=0)
        s = pd.Series(pi.importances_mean, index=Xte.columns).sort_values()
        s.plot.barh(title="Permutation importance (AUC drop)"); plt.tight_layout()
        plt.savefig(f"{OUT}/feature_importance.png", dpi=130); plt.close()
        imp_note = "feature_importance.png (install shap for SHAP)"

    # ---- report figure ----
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
    for n, mdl in fitted.items():
        f, t, _ = roc_curve(te[TARGET], mdl.predict_proba(Xte)[:, 1])
        ax[0].plot(f, t, label=n[:22])
    ax[0].plot([0, 1], [0, 1], "k--"); ax[0].set_title("ROC (test)"); ax[0].legend(fontsize=7)
    for p, l in [(p_raw, "raw"), (p_cal, "calibrated")]:
        a, b = calibration_curve(te[TARGET], p, n_bins=10, strategy="quantile"); ax[1].plot(b, a, "o-", label=l)
    ax[1].plot([0, 1], [0, 1], "k--"); ax[1].set_title("Calibration"); ax[1].legend()
    ax[2].plot(ts, [profit(te, p_cal, t) / 1e6 for t in ts]); ax[2].axvline(t_star, color="r", ls="--")
    ax[2].set_title(f"Profit vs cutoff (best {t_star:.2f})"); ax[2].set_ylabel("$M")
    plt.tight_layout(); plt.savefig(f"{OUT}/report.png", dpi=130); plt.close()

    # ---- save ----
    joblib.dump(dict(model=cal, baseline=baseline_from(tr), cutoff=t_star, version="1.0"), f"{OUT}/model.joblib")
    tr.drop(columns=[TARGET]).to_parquet(f"{OUT}/train_ref.parquet") if _has_pq() else tr.to_csv(f"{OUT}/train_ref.csv", index=False)
    json.dump(metrics, open(f"{OUT}/metrics.json", "w"), indent=2, default=float)
    print(json.dumps({k: v for k, v in metrics.items() if k != "validation"}, indent=2, default=float))
    print("explainability:", imp_note)


def _has_pq():
    try:
        import pyarrow; return True
    except ImportError:
        return False


if __name__ == "__main__":
    main()
