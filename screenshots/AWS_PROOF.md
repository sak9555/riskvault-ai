# AWS deployment evidence (2 Dec 2026)

RiskVault AI ran on AWS (Free plan, Sydney ap-southeast-2) and was cleaned up afterwards. Screenshots taken during the run.

**1. Model files synced to S3 from the server**

![sync](aws_01_s3_sync_terminal.png)

**2. Live API on the EC2 public IP: /health returned 200**

![health](aws_02_api_health_200.png)

**3. S3 bucket with the dated model artifacts**

![s3](aws_04_s3_artifacts.png)

**4. EC2 instance terminated after the demo**

![terminated](aws_06_ec2_terminated.png)

Stack: Docker (FastAPI + trained model) on EC2, IAM role with least-privilege access (no access keys), S3 for dated artifacts, CloudWatch Logs.
Limits: no CPU alarm; single server, HTTP only. The public IP no longer works.
**5. EC2 instance running**

![ec2](aws_03_ec2_running.jpg)

**6. CloudWatch logs: container requests**

![logs](aws_05_cloudwatch_logs.jpg)
