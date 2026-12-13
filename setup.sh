#!/bin/sh
set -e

BASE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VENV_DIR="$BASE_DIR/venv"
CONFIG_FILE="$BASE_DIR/config.json"

echo "=== Shrimp Boat Captain Initial Setup ==="


# 1. Check that python3 is available

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is not installed. On Alpine, run: apk add python3 py3-pip"
    exit 1
fi


# 2. Set up the Python virtual environment and dependencies

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment in $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
else
    echo "Virtual environment already exists, skipping creation."
fi

echo "Installing Python dependencies..."
if [ -f "$BASE_DIR/requirements.txt" ]; then
    "$VENV_DIR/bin/pip" install -q -r "$BASE_DIR/requirements.txt"
else
    "$VENV_DIR/bin/pip" install -q discord.py
fi


# 3. Create config.json interactively (without accidentally overwriting an existing one)

WRITE_CONFIG="yes"
if [ -f "$CONFIG_FILE" ]; then
    printf "config.json already exists. Overwrite it? [y/N]: "
    read -r OVERWRITE
    case "$OVERWRITE" in
        y|Y|yes|YES) WRITE_CONFIG="yes" ;;
        *) WRITE_CONFIG="no" ;;
    esac
fi

if [ "$WRITE_CONFIG" = "yes" ]; then
    while true; do
        printf "Enter your Discord Bot Token: "
        read -r BOT_TOKEN
        if [ -n "$BOT_TOKEN" ]; then
            break
        fi
        echo "Bot token cannot be empty."
    done

    while true; do
        printf "Enter bot command prefix (default is ^): "
        read -r PREFIX
        if [ -z "$PREFIX" ]; then
            PREFIX="^"
        fi
        break
    done

    while true; do
        printf "Enter initial Admin Discord User ID. More can be added later (numbers only): "
        read -r ADMIN_ID
        case "$ADMIN_ID" in
            ""|*[!0-9]*)
                echo "Please enter a valid numeric Discord User ID."
                ;;
            *)
                break
                ;;
        esac
    done

    printf "Should this admin also receive error logs via DM? [Y/n]: "
    read -r DM_ANSWER
    case "$DM_ANSWER" in
        n|N|no|NO) DM_LOGS="no" ;;
        *) DM_LOGS="yes" ;;
    esac

    # Use Python's json module so config.json is guaranteed to be valid JSON
    "$VENV_DIR/bin/python" -c "

import json, sys

token, admin_id, dm_logs, config_path, prefix = sys.argv[1:6]
aid = int(admin_id)
cfg = {
    'token': token,
    'prefix': prefix,
    'db_file': 'krillion_db.json',
    'error_dm_ids': [aid] if dm_logs == 'yes' else [],
    'admin_ids': [aid]
}
with open(config_path, 'w') as f:
    json.dump(cfg, f, indent=4)
    f.write('\n')
" "$BOT_TOKEN" "$ADMIN_ID" "$DM_LOGS" "$CONFIG_FILE" "$PREFIX"

    chmod 600 "$CONFIG_FILE"
    echo "Saved $CONFIG_FILE (permissions set to 600)."
fi


# 4. Make update.sh executable if present

if [ -f "$BASE_DIR/update.sh" ]; then
    chmod +x "$BASE_DIR/update.sh"
fi


# 5. Install and enable the OpenRC service (if running as root on Alpine)

if command -v rc-service >/dev/null 2>&1 && [ "$(id -u)" -eq 0 ]; then
    echo "Configuring OpenRC service (/etc/init.d/sbcbot)..."
    cat <<EOF > /etc/init.d/sbcbot
#!/sbin/openrc-run

name="SBC Krillion Bot"
description="Runs the Krillion Discord Bot"

command="$VENV_DIR/bin/python"
command_args="$BASE_DIR/sbc.py"

command_background=true
pidfile="/run/sbcbot.pid"

directory="$BASE_DIR"
output_log="/var/log/sbcbot.log"
error_log="/var/log/sbcbot.log"

depend() {
    need net
}
EOF
    chmod +x /etc/init.d/sbcbot
    rc-update add sbcbot default >/dev/null 2>&1 || true

    printf "Start sbcbot now? [Y/n]: "
    read -r START_NOW
    case "$START_NOW" in
        n|N|no|NO)
            echo "Setup complete! Start the bot later with: rc-service sbcbot start"
            ;;
        *)
            rc-service sbcbot restart
            rc-service sbcbot status
            ;;
    esac
else
    echo "OpenRC not detected (or not running as root) — skipped service setup."
    echo "Setup complete! You can run the bot with: $VENV_DIR/bin/python $BASE_DIR/sbc.py"
fi