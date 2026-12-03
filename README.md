# RiskVault AI – Intelligent Credit Risk & Loan Default Prediction Platform
Live API: https://riskvault-ai.onrender.com/docs
Live scorer page: dashboard/scorer.html
![Live scorer](screenshots/scorer_demo.png)
Policy assistant (RAG): ask "why was this declined?" and get the model's reasons plus the matching credit policy.
![Assistant](screenshots/assistant_demo.png)

End-to-end credit risk project: modelling, **business-driven decisions**, **calibration**, **fairness audit**,
**explainability**, **drift monitoring**, a **FastAPI** scoring service, an **Airflow** DAG and a **PostgreSQL → Power BI** mart.
## Demo
![Dashboard](screenshots/dashboard1.png)
![Loan performance](screenshots/dashboard2.png)
![Risk insights](screenshots/dashboard3.png)
![Model report](screenshots/report.png)

## Quick start
```bash
pip install -r requirements.txt
# optional: put Kaggle "Credit Risk Dataset" at data/credit_risk_dataset.csv (else synthetic data is generated)
python -m src.train                    # trains, calibrates, audits, writes artifacts/
python -m pytest -q tests              # tests
uvicorn api.main:app --reload          # http://localhost:8000/docs
docker build -t riskvault . && docker run -p 8000:8000 riskvault
```
Example call: `POST /score` with `{"person_age":28,"person_income":45000,"person_home_ownership":"RENT","loan_intent":"PERSONAL","loan_grade":"C","loan_amnt":12000,"loan_int_rate":13.5,"cb_person_default_on_file":"N"}`

## What makes it different
| Feature | Where |
|---|---|
| WoE/IV **scorecard** vs Random Forest vs XGBoost (AUC, PR-AUC, KS, Brier) | `src/train.py`, `src/features.py` |
| **Isotonic calibration** – "20% risk" really means ~20% | `src/train.py` |
| **Profit-optimal approval cutoff** (LGD 60%, interest income) chosen on validation, reported on test | `src/train.py` |
| **Fairness audit**: disparate impact (4/5 rule), AUC per group (gender, age band) | `artifacts/fairness.csv` |
| **SHAP** (or permutation-importance fallback) + per-applicant **reason codes** | `src/explain.py` |
| **PSI drift monitoring** – exit code 2 triggers retraining | `src/monitor.py` |
| API + Docker + Airflow + SQL mart | `api/`, `Dockerfile`, `dags/`, `sql/` |

## Results (synthetic data, 30k loans, test set)
See `artifacts/metrics.json` and `artifacts/report.png` after training. On the run included here: AUC ≈ 0.86, profit-optimal cutoff
raises simulated portfolio profit by several $M versus approving everyone, and all groups pass the 4/5 rule.
Honest note: on this data the scorecard is within ~0.003 AUC of gradient boosting – exactly why banks still use scorecards.

## Limitations (say these in interviews)
- Outcomes only exist for approved loans (selection bias). Reject inference is not implemented; next step: parcelling / augmentation.
- Synthetic data results are not real-world performance. Re-run on Kaggle/Lending Club data.
- Gender is audited only, never used as a model feature. Age is used by the model; check your jurisdiction's rules.
- Profit uses simplified economics (3-year simple interest, fixed LGD).

## Power BI
Connect to PostgreSQL view `mart_default_insights` (`sql/schema.sql`) to rebuild the NOVA dashboard (intent, grade, age, risk bucket, quarter drill).
## AWS deployment
Deployed and tested on 2 Dec 2026 (AWS Free plan, Sydney `ap-southeast-2`): the Docker image ran on EC2 (t3.micro) with an IAM role instead of access keys, model artifacts were synced to S3, and container logs went to CloudWatch. `/health` returned 200. The instance was terminated afterwards, so there is no live AWS URL; the live demo runs on Render. Evidence: `screenshots/AWS_PROOF.md` and `deploy/aws/`. No CPU alarm was set up; single server, HTTP only (learning deployment).
**AWS evidence (Dec 2026, Free plan, Sydney):**

| Step | Screenshot |
|---|---|
| Model artifacts synced to S3 from EC2 | ![S3 sync](screenshots/aws_01_s3_sync_terminal.png) |
| API `/health` returned 200 | ![health 200](screenshots/aws_02_api_health_200.png) |
| EC2 instance running | ![EC2 running](screenshots/aws_03_ec2_running.jpg) |
| Dated model files in S3 | ![S3 artifacts](screenshots/aws_04_s3_artifacts.png) |
| Container logs in CloudWatch | ![CloudWatch logs](screenshots/aws_05_cloudwatch_logs.jpg) |
| Instance terminated afterwards (no ongoing cost) | ![EC2 terminated](screenshots/aws_06_ec2_terminated.png) |
