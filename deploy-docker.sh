#!/bin/bash
# Plesk / Linux: Docker ile kurulumda git pull sonrası güncelleme.
# Kullanım: ./deploy-docker.sh  (chmod +x deploy-docker.sh)
set -e
cd "$(dirname "$0")"
echo ">>> git pull..."
git pull
echo ">>> docker compose build ve yeniden başlatma..."
docker compose up -d --build
echo ">>> Deploy tamamlandı. Subdomain Plesk Docker Proxy ile 127.0.0.1:5173'e yönlendirilmiş olmalı."
