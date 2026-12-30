#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/chan-pro"
mkdir -p "$APP_DIR"

if [ -f "/root/chan-pro-deploy.tar.gz" ]; then
  tar -xzf /root/chan-pro-deploy.tar.gz -C "$APP_DIR"
elif [ -f "./chan-pro-deploy.tar.gz" ]; then
  tar -xzf ./chan-pro-deploy.tar.gz -C "$APP_DIR"
fi

cd "$APP_DIR"

# Find Python 3.10+ (fallback to python3 / install python3.11 if TencentOS ships 3.8)
PY_BIN=""
for cand in python3.12 python3.11 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    VER=$("$cand" -c 'import sys; print(sys.version_info.major*100+sys.version_info.minor)' 2>/dev/null || echo 0)
    if [ "$VER" -ge 310 ]; then
      PY_BIN=$(command -v "$cand")
      break
    fi
  fi
done

if [ -z "$PY_BIN" ]; then
  echo ">>> Installing Python 3.11..."
  dnf install -y python3.11 python3.11-pip >/dev/null 2>&1 || yum install -y python3.11 python3.11-pip
  PY_BIN=$(command -v python3.11)
fi

echo ">>> Using Python: $PY_BIN ($($PY_BIN --version))"

# Create venv & install dependencies via Tsinghua mirror
if [ ! -d "$APP_DIR/backend/.venv" ]; then
  "$PY_BIN" -m venv "$APP_DIR/backend/.venv"
fi
"$APP_DIR/backend/.venv/bin/pip" install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple -q
"$APP_DIR/backend/.venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt" -i https://pypi.tuna.tsinghua.edu.cn/simple

# Create .env if missing
if [ ! -f "$APP_DIR/.env" ]; then
  RAND_SEC=$(openssl rand -hex 24 2>/dev/null || head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')
  cat > "$APP_DIR/.env" <<EOF
APP_PASSWORD=change-me-in-env
SESSION_SECRET=${RAND_SEC}
SECURE_COOKIE=false
PORT=8088
EOF
fi

# Open local firewalld if running
if systemctl is-active --quiet firewalld 2>/dev/null; then
  firewall-cmd --permanent --add-port=8088/tcp >/dev/null 2>&1 || true
  firewall-cmd --reload >/dev/null 2>&1 || true
fi

# Install systemd service for 24/7 auto-start & auto-restart
cat > /etc/systemd/system/chan-pro.service <<EOF
[Unit]
Description=Chan Theory Pro V3.1 (FastAPI + Vue 3)
After=network.target

[Service]
Type=simple
WorkingDirectory=$APP_DIR
EnvironmentFile=$APP_DIR/.env
ExecStart=$APP_DIR/backend/.venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8088
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable chan-pro
systemctl restart chan-pro
sleep 2

echo "=========================================="
systemctl --no-pager status chan-pro | head -n 12
echo "Health check:"
curl -s http://127.0.0.1:8088/api/health && echo ""
echo "=========================================="
echo "鉁?閮ㄧ讲鎴愬姛锛佽鍦ㄦ祻瑙堝櫒鎵撳紑: http://<YOUR_SERVER_IP>:8088"
