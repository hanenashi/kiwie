#!/usr/bin/env python3
"""Run a build stage, sample Linux worker resources, and preserve its exit status."""

import datetime
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import time

GIB = 1024**3
SAMPLE_SECONDS = 10
DISK_FLOOR = 35 * GIB


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sample(workspace):
    cpu = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, *fields = line.split()
        if key in ("MemAvailable:", "MemTotal:", "SwapTotal:", "SwapFree:"):
            memory[key.rstrip(":")] = int(fields[0]) * 1024
    vmstat = dict(line.split() for line in Path("/proc/vmstat").read_text().splitlines())
    disk_device = os.stat(workspace).st_dev
    disk_id = [str(os.major(disk_device)), str(os.minor(disk_device))]
    disk = next(
        (line.split() for line in Path("/proc/diskstats").read_text().splitlines()
         if line.split()[:2] == disk_id),
        None,
    )
    temperatures = {}
    for sensor in Path("/sys/class/hwmon").glob("hwmon*"):
        name = (sensor / "name").read_text().strip()
        for reading in sensor.glob("temp*_input"):
            try:
                temperatures[f"{name}/{reading.stem}"] = int(reading.read_text()) / 1000
            except (OSError, ValueError):
                continue
    return {
        "time": timestamp(),
        "cpu_total_ticks": sum(cpu),
        "cpu_idle_ticks": cpu[3] + cpu[4],
        "load1": os.getloadavg()[0],
        "disk_free_bytes": shutil.disk_usage(workspace).free,
        "disk_read_bytes": int(disk[5]) * 512 if disk else None,
        "disk_write_bytes": int(disk[9]) * 512 if disk else None,
        "disk_busy_ms": int(disk[12]) if disk else None,
        "oom_kills": int(vmstat.get("oom_kill", 0)),
        "swap_pages_in": int(vmstat["pswpin"]),
        "swap_pages_out": int(vmstat["pswpout"]),
        "temperatures_c": temperatures,
        **memory,
    }


def terminate_group(child):
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        child.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait()


def run(workspace, stage, command):
    logs = workspace / "logs"
    stage_log = logs / f"{stage}.log"
    status_path = logs / f"{stage}.status"
    started = time.monotonic()
    initial = sample(workspace)
    if initial["disk_free_bytes"] < DISK_FLOOR:
        sys.exit(f"Only {initial['disk_free_bytes'] // GIB} GiB free. Stage paused.")
    if stage == "src-fetch" and initial["disk_free_bytes"] < 100 * GIB:
        sys.exit("Start with at least 100 GiB free for Chromium.")
    with stage_log.open("a") as log, (logs / f"{stage}.metrics.jsonl").open("a") as metrics:
        print(f"[{timestamp()}] {shlex.join(command)}", file=log, flush=True)
        print(f"Logs: {stage_log}", flush=True)
        child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        status_path.write_text(f"running since {timestamp()}\n")
        reason = ""
        code = 1
        try:
            while True:
                now = sample(workspace)
                print(json.dumps(now), file=metrics, flush=True)
                if now["disk_free_bytes"] < DISK_FLOOR:
                    reason = "free disk dropped below 35 GiB"
                    break
                if now["oom_kills"] > initial["oom_kills"]:
                    reason = "system OOM kill detected"
                    break
                try:
                    result = child.wait(timeout=SAMPLE_SECONDS)
                    final_sample = sample(workspace)
                    print(json.dumps(final_sample), file=metrics, flush=True)
                    if final_sample["oom_kills"] > initial["oom_kills"]:
                        reason = "system OOM kill detected"
                        break
                    code = result if result >= 0 else 128 - result
                    break
                except subprocess.TimeoutExpired:
                    continue
        except KeyboardInterrupt:
            reason = "interrupted"
            code = 130
        finally:
            terminate_group(child)
            elapsed = int(time.monotonic() - started)
            result_text = f"{timestamp()} exit={code} elapsed_seconds={elapsed}"
            if reason:
                result_text += f" ({reason})"
            print(result_text, file=log, flush=True)
            status_path.write_text(result_text + "\n")
            print(result_text, flush=True)
        return code


def interrupt(_signum, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, interrupt)
    sys.exit(run(Path(sys.argv[1]), sys.argv[2], sys.argv[3:]))
