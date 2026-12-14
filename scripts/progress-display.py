#!/usr/bin/env python3
"""Live Chromium worker status and a tmux-friendly log stream."""

from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

STAGES = (
    ("sync", "Android dependency sync"),
    ("hooks", "Toolchain setup"),
    ("gn", "GN generation"),
    ("compile", "ARM64 APK compilation"),
)
GIB = 1024**3


def current_stage(logs):
    candidates = []
    for stage, label in STAGES:
        status = logs / f"{stage}.status"
        try:
            candidates.append((status.stat().st_mtime, stage, label, status.read_text().strip()))
        except FileNotFoundError:
            continue
    if not candidates:
        return None, "Checkout preparation", "Waiting for a stage"
    _, stage, label, status = max(candidates)
    return stage, label, status


def last_bytes(path, limit=4096):
    try:
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - limit))
            return stream.read(limit).decode(errors="replace")
    except FileNotFoundError:
        return ""


def resource_line(workspace, stage):
    free = shutil.disk_usage(workspace).free / GIB
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value, *_ = line.split()
        if key in ("MemAvailable:", "MemTotal:", "SwapFree:", "SwapTotal:"):
            memory[key[:-1]] = int(value) / 1024**2
    ram = memory["MemTotal"] - memory["MemAvailable"]
    swap = memory["SwapTotal"] - memory["SwapFree"]
    metrics = last_bytes(workspace / "logs" / f"{stage}.metrics.jsonl").splitlines()
    write = ""
    if len(metrics) >= 3:
        try:
            a, b = map(json.loads, metrics[-2:])
            seconds = (datetime.fromisoformat(b["time"]) - datetime.fromisoformat(a["time"])).total_seconds()
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(b["time"])).total_seconds()
            if seconds > 0 and age < 25 and a["disk_write_bytes"] is not None and b["disk_write_bytes"] is not None:
                rate = (b["disk_write_bytes"] - a["disk_write_bytes"]) / seconds / 1024**2
                write = f" | Writes {rate:.0f} MiB/s"
        except (ValueError, TypeError, KeyError):
            pass
    return f"RAM {ram:.1f}/{memory['MemTotal']:.1f} GiB | Swap {swap:.1f} GiB | Disk free {free:.0f} GiB{write}"


def activity_line(status):
    commands = subprocess.check_output(
        ["ps", "-u", str(os.getuid()), "-o", "comm="], text=True,
    ).split()
    counts = Counter(
        "Git transfer" if item.startswith("git-remote-") else item
        for item in commands
        if item.startswith(("git-remote-", "clang", "ninja", "siso", "cipd", "java", "ld.lld"))
    )
    items = [f"{label} ×{count}" for label, count in counts.items()]
    if status.startswith("running since "):
        start = datetime.fromisoformat(status.removeprefix("running since "))
        minutes, seconds = divmod(int((datetime.now(timezone.utc) - start).total_seconds()), 60)
        items.insert(0, f"Stage elapsed {minutes}m {seconds:02d}s")
    return " | ".join(items)


def show_status(workspace):
    logs = workspace / "logs"
    while True:
        stage, label, status = current_stage(logs)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        print("\033[H\033[2J", end="")
        print(f"Kurobuild | Chromium Android ARM64 | {stamp}")
        print(f"Stage  {label}")
        print(status)
        print(resource_line(workspace, stage))
        print(activity_line(status))
        print(f"System load (1 min) {Path('/proc/loadavg').read_text().split()[0]}")
        print()
        print("PgUp or mouse wheel: scroll log | q: return to live | Ctrl+b then d: detach")
        sys.stdout.flush()
        time.sleep(3)


def follow(workspace):
    logs = workspace / "logs"
    active = None
    position = 0
    while True:
        stage, label, _ = current_stage(logs)
        path = logs / (f"{stage}.log" if stage else "resume-pipeline.log")
        try:
            with path.open() as stream:
                if path != active:
                    print(f"\n--- {label} | {path.name} ---", flush=True)
                    active = path
                    position = 0
                    if path.stat().st_size > 12000:
                        stream.seek(path.stat().st_size - 12000)
                        stream.readline()
                        position = stream.tell()
                stream.seek(position)
                for line in stream.read(16000).splitlines():
                    line = re.sub(r"(https?://[^\s?#]+)\?[^\s]+", r"\1?[redacted]", line)
                    print(line, flush=True)
                position = stream.tell()
        except FileNotFoundError:
            pass
        time.sleep(1)


if __name__ == "__main__":
    command, path = sys.argv[1:]
    (show_status if command == "dashboard" else follow)(Path(path))
