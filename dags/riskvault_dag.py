"""Airflow DAG: daily ETL -> drift check -> (retrain if drifted) -> batch score."""
from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import BranchPythonOperator

PROJECT = "/opt/riskvault"

def choose(**ctx):
    import subprocess
    rc = subprocess.run(["python", "-m", "src.monitor", f"{PROJECT}/data/new_applications.csv"], cwd=PROJECT).returncode
    return "retrain" if rc == 2 else "skip_retrain"

with DAG("riskvault_daily", start_date=datetime(2026, 1, 1), schedule="@daily", catchup=False) as dag:
    extract = BashOperator(task_id="extract_load", bash_command=f"psql $DB_URL -f {PROJECT}/sql/etl.sql")
    drift = BranchPythonOperator(task_id="drift_check", python_callable=choose)
    retrain = BashOperator(task_id="retrain", bash_command=f"cd {PROJECT} && python -m src.train")
    skip = BashOperator(task_id="skip_retrain", bash_command="echo stable")
    done = BashOperator(task_id="refresh_dashboard", bash_command="echo 'Power BI scheduled refresh picks up mart tables'",
                        trigger_rule="none_failed_min_one_success")
    extract >> drift >> [retrain, skip] >> done
