#!/usr/bin/env bash
# Runs on the server. Expects /tmp/lf-backend.tgz, /tmp/lf-web.tgz, /tmp/lf.env and $SITE.
set -euo pipefail
sudo apt-get update -y -q
sudo apt-get install -y -q python3-venv nodejs caddy
if ! swapon --show | grep -q swap; then   # 1 GB RAM: a little swap keeps pip and node from being killed
  sudo fallocate -l 1G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile >/dev/null && sudo swapon /swapfile
fi
sudo mkdir -p /opt/leadflow/backend /opt/leadflow/web && sudo chown -R "$USER" /opt/leadflow
tar xzf /tmp/lf-backend.tgz -C /opt/leadflow/backend
tar xzf /tmp/lf-web.tgz -C /opt/leadflow/web
install -m 600 /tmp/lf.env /opt/leadflow/.env
python3 -m venv /opt/leadflow/backend/.venv
/opt/leadflow/backend/.venv/bin/pip install -q --no-cache-dir -r /opt/leadflow/backend/requirements.txt

sudo tee /etc/systemd/system/leadflow-api.service >/dev/null <<UNIT
[Unit]
Description=Leadflow API
After=network.target
[Service]
User=$USER
WorkingDirectory=/opt/leadflow/backend
EnvironmentFile=/opt/leadflow/.env
ExecStart=/opt/leadflow/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
sudo tee /etc/systemd/system/leadflow-web.service >/dev/null <<UNIT
[Unit]
Description=Leadflow web
After=network.target
[Service]
User=$USER
WorkingDirectory=/opt/leadflow/web
Environment=PORT=3000 HOSTNAME=127.0.0.1 NODE_ENV=production
ExecStart=/usr/bin/node server.js
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
sudo tee /etc/caddy/Caddyfile >/dev/null <<CADDY
$SITE${EXTRA_HOST:+, $EXTRA_HOST} {
	encode gzip
	@api path /api/* /webhooks/* /health
	reverse_proxy @api 127.0.0.1:8000 {
		flush_interval -1
	}
	reverse_proxy 127.0.0.1:3000
}
CADDY
sudo systemctl daemon-reload
sudo systemctl enable --now leadflow-api leadflow-web
sudo systemctl restart caddy
echo "deployed: https://$SITE"
