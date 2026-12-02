#!/bin/bash
# Run ON the EC2 server (Amazon Linux 2023):   bash ec2_setup.sh
# Installs Docker, adds swap (small servers run out of memory while training), builds RiskVault AI and starts it on port 80.
set -euo pipefail
REPO_URL="${1:-https://github.com/sak9555/riskvault-ai.git}"
REGION="${AWS_REGION:-ap-south-1}"

sudo dnf install -y docker git
sudo systemctl enable --now docker

if [ ! -f /swapfile ]; then
  sudo dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none
  sudo chmod 600 /swapfile && sudo mkswap /swapfile >/dev/null && sudo swapon /swapfile
fi

cd ~
rm -rf riskvault-ai && git clone "$REPO_URL" riskvault-ai && cd riskvault-ai
echo "Building image (this trains the model, takes several minutes)..."
sudo docker build -t riskvault .

sudo docker rm -f riskvault >/dev/null 2>&1 || true
sudo docker run -d --name riskvault --restart unless-stopped -p 80:8000 \
  --log-driver=awslogs --log-opt awslogs-region="$REGION" \
  --log-opt awslogs-group=riskvault --log-opt awslogs-create-group=true \
  riskvault

sleep 5
echo "Local check:"; curl -s http://localhost/health || true; echo
echo "Done. Open  http://<your-public-ip>/docs  in your browser."
