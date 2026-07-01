#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-9091}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${ROOT}/.venv"
ADDON="${ROOT}/claude_ios_session_expirer.py"

if [[ ! -d "${VENV}" ]]; then
  python3 -m venv "${VENV}"
fi

"${VENV}/bin/python" -m pip install --upgrade pip
"${VENV}/bin/python" -m pip install "mitmproxy==11.0.2"

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo "Claude iOS Session Expirer is running in aggressive mode."
echo "Set iPhone Wi-Fi HTTP Proxy to Manual:"
echo "  Server: ${LAN_IP:-<your-computer-lan-ip>}"
echo "  Port:   ${PORT}"
echo "Certificate URL on iPhone Safari: http://mitm.it"
echo "Expected success log: SESSION_EXPIRED ... -> 401"

exec "${VENV}/bin/mitmdump" --listen-host 0.0.0.0 --listen-port "${PORT}" -s "${ADDON}"
