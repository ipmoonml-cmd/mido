#!/usr/bin/env bash
# Mido — one-command installer for Linux
#
#   curl -fsSL https://raw.githubusercontent.com/ipmoonml-cmd/mido/main/install.sh | bash
#
# Downloads install.py (the real installer) and runs it. Anything you pass
# to this script is forwarded, e.g.:
#   ... | bash -s -- --dir ~/my-bot --update
set -euo pipefail

INSTALLER_RAW="https://raw.githubusercontent.com/ipmoonml-cmd/mido/main/install.py"
TMP_INSTALLER="$(mktemp /tmp/mido-install-XXXXXX.py)"
trap 'rm -f "$TMP_INSTALLER"' EXIT

need_cmd() {
    command -v "$1" >/dev/null 2>&1
}

if ! need_cmd python3; then
    echo "python3 is missing — trying to install it..."
    if need_cmd apt-get; then
        sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip git curl
    elif need_cmd dnf; then
        sudo dnf install -y python3 git curl
    elif need_cmd pacman; then
        sudo pacman -Sy --noconfirm python git curl
    elif need_cmd zypper; then
        sudo zypper --non-interactive install python3 git curl
    elif need_cmd apk; then
        sudo apk add python3 git curl
    else
        echo "[x] install Python 3.10+ yourself, then re-run this script."
        exit 1
    fi
fi

if need_cmd curl; then
    curl -fsSL "$INSTALLER_RAW" -o "$TMP_INSTALLER"
elif need_cmd wget; then
    wget -qO "$TMP_INSTALLER" "$INSTALLER_RAW"
else
    echo "[x] curl or wget is required."
    exit 1
fi

python3 "$TMP_INSTALLER" "$@"
