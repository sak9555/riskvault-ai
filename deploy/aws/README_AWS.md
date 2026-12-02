# Deploying RiskVault AI on AWS (EC2 + S3 + IAM + CloudWatch)

> Written without access to an AWS account, so **button names can differ slightly** in your console. If a screen looks different, take a screenshot and ask. Check the current free tier / credit rules on the AWS Free Tier page before you start.

## What you will build
```
 Your laptop / scorer.html  --HTTP-->  EC2 server (Docker: FastAPI + model)  --logs-->  CloudWatch
                                          |  IAM role (no passwords in code)
                                          +--> S3 bucket: dated copies of model + metrics
```
Region for everything: **Asia Pacific (Mumbai) ap-south-1**.

## Phase 0 — Safety first (do not skip)
1. Billing → **Budgets** → create a monthly cost budget of about ₹100 with an email alert.
2. Remember the **Phase 9 cleanup**. A forgotten running server is the usual surprise bill.

## Phase 1 — S3 bucket (storage)
1. Search **S3** → **Create bucket**.
2. Name: `riskvault-artifacts-<yourname>-<4 random digits>` (names are global). Region ap-south-1.
3. Keep **Block all public access = ON**. Click **Create bucket**. Write the name down.

## Phase 2 — IAM role (permissions without passwords)
1. Search **IAM** → **Policies** → **Create policy** → **JSON** tab. Paste the contents of `iam_policy.json` and replace `REPLACE_WITH_YOUR_BUCKET_NAME` (twice) with your bucket name. Name it `riskvault-ec2-policy`.
2. **Roles** → **Create role** → trusted entity **AWS service** → use case **EC2** → attach `riskvault-ec2-policy` → name it `riskvault-ec2-role`.
Why: the server may read and write only this one bucket and its own logs (least privilege).

## Phase 3 — Launch the server
1. Search **EC2** → **Launch instance**.
2. Name `riskvault-api`. Image: **Amazon Linux 2023**. Type: choose one marked **Free tier eligible** (for example t3.micro).
3. **Key pair:** choose "Proceed without a key pair". You will connect from the browser.
4. **Network settings → Edit**: create a new security group and add rules:
   - SSH (22): source **My IP**
   - HTTP (80): source **Anywhere (0.0.0.0/0)** (demo only)
5. **Advanced details → IAM instance profile:** select `riskvault-ec2-role`.
6. Storage: 12 GiB is enough. Click **Launch instance**.

## Phase 4 — Install and run
1. EC2 → Instances → select the instance → **Connect** → **EC2 Instance Connect** → **Connect**. A browser terminal opens.
2. Run (copy the file content from `ec2_setup.sh` or type the commands):
   ```
   curl -O https://raw.githubusercontent.com/sak9555/riskvault-ai/main/deploy/aws/ec2_setup.sh
   bash ec2_setup.sh
   ```
   (This works after you push the `deploy` folder to GitHub, see below.) It takes **5–15 minutes** because the model trains during the Docker build.
3. At the end it prints a health check from the server.

## Phase 5 — Test it
1. In the EC2 console, copy the instance's **Public IPv4 address**.
2. Browser: `http://<public-ip>/docs`. You should see the FastAPI page (use `http`, not `https`).
3. On your laptop PowerShell, from the `deploy\aws` folder: `.\smoke_test.ps1 -Ip <public-ip>`.
4. For your scorer page, change the line `const API="https://riskvault-ai.onrender.com"` to `const API="http://<public-ip>"` in `dashboard\scorer.html` (open the file from your laptop; a page hosted on https cannot call an http server).

## Phase 6 — Use S3 (versioned model artifacts)
In the browser terminal on the server:
```
curl -O https://raw.githubusercontent.com/sak9555/riskvault-ai/main/deploy/aws/s3_sync.sh
bash s3_sync.sh <your-bucket-name>
```
Then S3 → your bucket → `runs/<date>/` should contain `model.joblib`, `metrics.json` and the report images.

## Phase 7 — CloudWatch (monitoring)
1. **Logs:** CloudWatch → Log groups → `riskvault` → open the stream. You should see the API requests.
2. **Alarm:** CloudWatch → Alarms → Create alarm → Select metric → EC2 → Per-Instance Metrics → your instance → **CPUUtilization** → threshold **greater than 80%** for 5 minutes → notification to your email (create an SNS topic when asked) → name `riskvault-high-cpu`.

## Phase 8 — Screenshots to keep (for README and LinkedIn)
EC2 instance running, `/docs` page on the public IP, S3 bucket with `runs/`, CloudWatch logs, the alarm. Add them to a `screenshots` folder.

## Phase 9 — Cleanup (when the demo is done)
1. EC2 → select the instance → **Instance state → Terminate**.
2. S3 → empty the bucket, then delete it (or keep it: storage is cheap but not always free).
3. CloudWatch → delete the `riskvault` log group and the alarm.
4. Billing → check the next day that nothing is running.
Take your screenshots **before** cleanup. The public IP changes if you stop and start the instance.

## What to say in an interview
"I containerised the credit-risk API and deployed it on EC2 with an IAM role instead of access keys, stored dated model artifacts in S3, shipped container logs to CloudWatch and set a CPU alarm. I put a budget alert on the account and terminated the instance after the demo."

## Limitations (be upfront about them)
Single server, no load balancer, no HTTPS, open to the internet on port 80, so it is a learning deployment and not production. Next steps would be an Application Load Balancer with HTTPS, auto-restart, and CI/CD with GitHub Actions.
