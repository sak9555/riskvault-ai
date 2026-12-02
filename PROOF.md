# AWS deployment evidence (2 Dec 2026)

RiskVault AI was deployed on AWS (Free plan, Sydney `ap-southeast-2`) and then cleaned up. These are photos of the console taken during the run. The account ID is cropped out.

| # | What it shows | File |
|---|---------------|------|
| 1 | `s3_sync.sh` uploading 6 model/report files to S3 `runs/2026-12-02-1736/` | `01_s3_sync_terminal.jpg` |
| 2 | Live API on the EC2 public IP: `GET /health` returned **200**, `{"status":"ok","model_version":"1.0"}` | `02_api_health_200.jpg` |
| 3 | EC2 `riskvault-api` (t3.micro) **Running**, IAM role `riskvault-ec2-role` attached | `03_ec2_running.jpg` |
| 4 | S3 bucket `runs/2026-12-02-1736/` with `model.joblib`, `metrics.json`, `report.png`, etc. | `04_s3_artifacts.jpg` |
| 5 | CloudWatch log group `riskvault`: container requests (`/health`, `/docs`, `/openapi.json` 200 OK) | `05_cloudwatch_logs.jpg` |

## Stack
Docker container (FastAPI + trained model) on EC2 Amazon Linux 2023, IAM role with least-privilege S3/Logs access (no access keys in code), S3 for dated model artifacts, CloudWatch Logs via the Docker `awslogs` driver.

## Not done / limits
- No CPU alarm was created.
- Single server, HTTP only, port 80 open to the internet, so this is a learning deployment, not production.
- Instance terminated after the demo; the public IP in the photos no longer works.
