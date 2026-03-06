#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"

if [ ! -f "$APP_DIR/app.py" ] || [ ! -f "$APP_DIR/requirements.txt" ]; then
  echo "Invalid APP_DIR: $APP_DIR" >&2
  exit 1
fi

sudo dnf update -y
sudo dnf install -y python3 git nginx
sudo systemctl enable --now nginx

cd "$APP_DIR"
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

echo "Done. APP_DIR=$APP_DIR"
echo "Next:"
echo "1) Edit deploy/aws/smartir_backend.service (path + DB_PATH)"
echo "2) Copy service + nginx config to /etc"
echo "3) Enable service and reload nginx"
