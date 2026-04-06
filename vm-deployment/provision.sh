#!/bin/bash
# ═══════════════════════════════════════════════════════
#  NT533 — VM Provision Script
#  Cài đặt: Python 3.11, PostgreSQL 15, Gunicorn, Systemd service
# ═══════════════════════════════════════════════════════
set -e
export DEBIAN_FRONTEND=noninteractive

echo "=============================================="
echo " NT533 Benchmark VM Provisioning"
echo "=============================================="

# ── 1. System Update ─────────────────────────────────
echo "[1/7] Updating system packages..."
apt-get update -qq
apt-get upgrade -y -qq

# ── 2. Install dependencies ───────────────────────────
echo "[2/7] Installing system dependencies..."
apt-get install -y -qq \
    python3.11 python3.11-venv python3-pip \
    postgresql postgresql-contrib libpq-dev \
    gcc curl wget git build-essential \
    htop sysstat net-tools

# ── 3. Configure PostgreSQL ───────────────────────────
echo "[3/7] Configuring PostgreSQL..."
systemctl start postgresql
systemctl enable postgresql

DB_USER="postgres"
DB_PASS="postgres123"
DB_NAME="benchmark_db"

sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '${DB_PASS}';"
sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME};" 2>/dev/null || echo "DB already exists"

# Allow local password auth
PG_HBA="/etc/postgresql/14/main/pg_hba.conf"
# Check version
PG_VERSION=$(ls /etc/postgresql/)
PG_HBA="/etc/postgresql/${PG_VERSION}/main/pg_hba.conf"
sed -i 's/peer/md5/g' $PG_HBA
sed -i 's/ident/md5/g' $PG_HBA
systemctl restart postgresql

# ── 4. Setup Python venv ──────────────────────────────
echo "[4/7] Setting up Python virtual environment..."
APP_DIR="/opt/benchmark-app"
VENV_DIR="/opt/benchmark-venv"

python3.11 -m venv $VENV_DIR
source $VENV_DIR/bin/activate
pip install --upgrade pip -q
pip install -r $APP_DIR/requirements.txt -q
deactivate

# ── 5. Create .env file ───────────────────────────────
echo "[5/7] Creating environment config..."
cat > $APP_DIR/.env << EOF
DB_USER=postgres
DB_PASS=postgres123
DB_HOST=localhost
DB_PORT=5432
DB_NAME=benchmark_db
ENV_NAME=vm
EOF

# ── 6. Initialize Database ────────────────────────────
echo "[6/7] Initializing database..."
cd $APP_DIR
PGPASSWORD=$DB_PASS source $VENV_DIR/bin/activate && \
DB_USER=$DB_USER DB_PASS=$DB_PASS DB_HOST=localhost DB_PORT=5432 DB_NAME=$DB_NAME ENV_NAME=vm \
python3 -c "from app import init_db; init_db()" || echo "DB init will run on first start"
deactivate

# ── 7. Create Systemd Service ─────────────────────────
echo "[7/7] Creating systemd service..."
cat > /etc/systemd/system/benchmark.service << EOF
[Unit]
Description=NT533 Benchmark Flask App
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=vagrant
WorkingDirectory=/opt/benchmark-app
Environment="PATH=/opt/benchmark-venv/bin"
EnvironmentFile=/opt/benchmark-app/.env
ExecStartPre=/opt/benchmark-venv/bin/python3 -c "from app import init_db; init_db()"
ExecStart=/opt/benchmark-venv/bin/gunicorn \
    --bind 0.0.0.0:5000 \
    --workers 4 \
    --threads 2 \
    --timeout 120 \
    --access-logfile /var/log/benchmark-access.log \
    --error-logfile /var/log/benchmark-error.log \
    app:app
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Set permissions for log files
touch /var/log/benchmark-access.log /var/log/benchmark-error.log
chown vagrant:vagrant /var/log/benchmark-access.log /var/log/benchmark-error.log

# Enable & start service
systemctl daemon-reload
systemctl enable benchmark
systemctl start benchmark

# ── Done ──────────────────────────────────────────────
echo ""
echo "=============================================="
echo " ✅ Provisioning COMPLETE!"
echo "    App running at: http://192.168.56.10:5000"
echo "    OR forwarded:   http://localhost:5000"
echo " Service status: systemctl status benchmark"
echo "=============================================="
