#!/usr/bin/env bash
# Publish two sanitized SMART fields without giving the dashboard disk access.
set -euo pipefail

if [[ $EUID != 0 || $(hostname -s) != kurobuild || ! -b /dev/sda ]]; then
    echo 'Run with sudo on Kurobuild with its SATA SSD present.' >&2
    exit 1
fi
if systemctl is-active --quiet kiwie-smart.timer; then
    exit 0
fi

read -r -d '' filter <<'PY' || :
import json
import os
import sys
import tempfile
import time

try:
    data = json.load(sys.stdin)
except ValueError:
    data = {}
attributes = data.get("ata_smart_attributes", {}).get("table", [])
crc = next((item.get("raw", {}).get("value") for item in attributes if item.get("id") == 199), None)
temperature = data.get("temperature", {}).get("current")
if temperature is None:
    temperature = next((item.get("raw", {}).get("value") for item in attributes if item.get("id") == 194), None)
if not isinstance(temperature, int) or not 0 < temperature < 150:
    temperature = None
with tempfile.NamedTemporaryFile(mode="w", prefix="kiwie-smart-", dir="/run", delete=False) as file:
    json.dump({"time": time.time(), "temperature_c": temperature, "crc_errors": crc}, file)
    os.fchmod(file.fileno(), 0o644)
os.replace(file.name, "/run/kiwie-smart-sda.json")
PY

exec systemd-run --quiet --unit=kiwie-smart --on-active=1s --on-unit-active=60s \
    --timer-property=AccuracySec=5s \
    --property=ProtectSystem=strict --property=ProtectHome=yes \
    --property=ReadWritePaths=/run --property=NoNewPrivileges=yes \
    --property=DevicePolicy=closed --property='DeviceAllow=/dev/sda rw' \
    /bin/sh -c '/usr/sbin/smartctl -n standby,0 -Aj /dev/sda | /usr/bin/python3 -c "$1"' smart "$filter"
