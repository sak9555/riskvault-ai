#!/bin/bash
# Run ON the EC2 server:  bash s3_sync.sh my-bucket-name
# Copies the trained model and metrics out of the running container and stores a dated copy in S3 (versioned runs).
set -euo pipefail
BUCKET="${1:?usage: bash s3_sync.sh <bucket-name>}"
STAMP=$(date +%Y-%m-%d-%H%M)
rm -rf /tmp/art && sudo docker cp riskvault:/app/artifacts /tmp/art && sudo chown -R "$USER" /tmp/art
aws s3 sync /tmp/art "s3://$BUCKET/runs/$STAMP/"
echo "Uploaded to s3://$BUCKET/runs/$STAMP/"
aws s3 ls "s3://$BUCKET/runs/$STAMP/"
