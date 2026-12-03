#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$PROJECT_DIR/.env"
SERVICE_NAME="arzino-bot"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
DATA_DIR="/var/lib/${SERVICE_NAME}"
BROWSER_DIR="$PROJECT_DIR/.playwright"

if [[ "${EUID}" -ne 0 ]]; then
    echo "Run this installer with sudo: sudo bash install_ubuntu.sh" >&2
    exit 1
fi

if [[ ! -r /etc/os-release ]] || ! grep -qiE '^(ID|ID_LIKE)=.*(ubuntu|debian)' /etc/os-release; then
    echo "This installer supports Ubuntu and Debian." >&2
    exit 1
fi

SERVICE_USER="${SUDO_USER:-root}"
SERVICE_GROUP="$(id -gn "$SERVICE_USER")"

as_service_user() {
    if [[ "$SERVICE_USER" == "root" ]]; then
        "$@"
    else
        runuser -u "$SERVICE_USER" -- "$@"
    fi
}

echo "Installing system packages..."
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv python3-pip ca-certificates

if [[ ! -f "$ENV_FILE" ]]; then
    cp "$PROJECT_DIR/.env.example" "$ENV_FILE"
fi

CURRENT_TOKEN="$(sed -n 's/^BOT_TOKEN=//p' "$ENV_FILE" | tr -d '\r' | head -n 1)"
if [[ -z "$CURRENT_TOKEN" || "$CURRENT_TOKEN" == "PASTE_YOUR_TELEGRAM_BOT_TOKEN" ]]; then
    read -r -s -p "Enter the Telegram bot token: " BOT_TOKEN
    echo
    if [[ -z "$BOT_TOKEN" ]]; then
        echo "BOT_TOKEN cannot be empty." >&2
        exit 1
    fi
    TEMP_ENV="$(mktemp)"
    awk '!/^BOT_TOKEN=/' "$ENV_FILE" > "$TEMP_ENV"
    printf 'BOT_TOKEN=%s\n' "$BOT_TOKEN" >> "$TEMP_ENV"
    install -o "$SERVICE_USER" -g "$SERVICE_GROUP" -m 600 "$TEMP_ENV" "$ENV_FILE"
    rm -f "$TEMP_ENV"
    unset BOT_TOKEN
fi

if ! grep -q '^TELEGRAM_API_BASE_URL=' "$ENV_FILE"; then
    printf '\nTELEGRAM_API_BASE_URL=https://api.telegram.org\n' >> "$ENV_FILE"
fi
install -d -o "$SERVICE_USER" -g "$SERVICE_GROUP" -m 750 "$DATA_DIR"
if ! grep -q '^LANGUAGE_DB_PATH=' "$ENV_FILE"; then
    printf 'LANGUAGE_DB_PATH=%s/user_languages.sqlite3\n' "$DATA_DIR" >> "$ENV_FILE"
fi
chown "$SERVICE_USER:$SERVICE_GROUP" "$ENV_FILE"
chmod 600 "$ENV_FILE"

python3 -m venv "$PROJECT_DIR/.venv"
if [[ -d "$PROJECT_DIR/.venv" ]]; then
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$PROJECT_DIR/.venv"
fi
as_service_user "$PROJECT_DIR/.venv/bin/python" -m pip install --upgrade pip
as_service_user "$PROJECT_DIR/.venv/bin/python" -m pip install -r "$PROJECT_DIR/requirements.txt"
DEBIAN_FRONTEND=noninteractive "$PROJECT_DIR/.venv/bin/python" -m playwright install-deps chromium
install -d -o "$SERVICE_USER" -g "$SERVICE_GROUP" -m 750 "$BROWSER_DIR"
as_service_user env PLAYWRIGHT_BROWSERS_PATH="$BROWSER_DIR" "$PROJECT_DIR/.venv/bin/python" -m playwright install chromium

cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=Arzino Telegram Bot
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_GROUP
WorkingDirectory="$PROJECT_DIR"
EnvironmentFile="$ENV_FILE"
Environment=PYTHONUNBUFFERED=1
Environment=PLAYWRIGHT_BROWSERS_PATH=$BROWSER_DIR
ExecStart="$PROJECT_DIR/.venv/bin/python" "$PROJECT_DIR/main.py"
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now "$SERVICE_NAME"

if systemctl is-active --quiet "$SERVICE_NAME"; then
    echo "Arzino is installed and running."
    echo "Logs: sudo journalctl -u $SERVICE_NAME -f"
else
    echo "Arzino failed to start. Recent logs:" >&2
    journalctl -u "$SERVICE_NAME" -n 40 --no-pager >&2 || true
    exit 1
fi
