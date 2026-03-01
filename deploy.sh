#!/bin/bash
# Plesk / Linux sunucuda: git pull sonrası build + servis yenileme.
# Kullanım: ./deploy.sh  (chmod +x deploy.sh gerekir)
set -e
cd "$(dirname "$0")"
echo ">>> git pull..."
git pull
echo ">>> backend pip install..."
cd backend && .venv/bin/pip install -r requirements.txt -q && cd ..
echo ">>> frontend build..."
cd frontend && npm ci && npm run build && cd ..
echo ">>> servisleri yeniden başlat (sudo gerekebilir)..."
if command -v systemctl >/dev/null 2>&1; then
  sudo systemctl restart seo-backend seo-celery 2>/dev/null || echo "systemd servisleri bulunamadı; backend/celery'yi elle yeniden başlatın."
else
  echo "systemctl yok; backend ve celery'yi elle yeniden başlatın."
fi
echo ">>> Deploy tamamlandı."
