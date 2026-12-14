#!/usr/bin/env python3
"""Run a build stage, sample Linux worker resources, and preserve its exit status."""

import datetime
from functools import lru_cache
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
ATA_ERROR = r"ata[0-9]+(?:\.[0-9]+)?:.*(?:interface fatal error|ATA bus error|(?:hard|soft) resetting link|softreset failed|failed command:|SError:.*(?:UnrecovData|Handshk))"
FS_ERROR = r"I/O error.*dev |(?:EXT4-fs|BTRFS|XFS).*error|JBD2:.*(?:error|abort)|remounting filesystem read-only"
OOM_ERROR = r"oom-kill|Out of memory:|Killed process [0-9]+"
STORAGE_ERROR = f"{ATA_ERROR}|{FS_ERROR}"
SMART_PATH = Path("/run/kiwie-smart-sda.json")
SMART_MAX_AGE = 150


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def read_text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def integer_file(path):
    try:
        return int(read_text(path))
    except ValueError:
        return None


@lru_cache(maxsize=1)
def cpu_model():
    return next((
        line.partition(":")[2].strip()
        for line in read_text("/proc/cpuinfo").splitlines()
        if line.startswith("model name")
    ), None)


@lru_cache(maxsize=1)
def network_interfaces():
    physical = tuple(sorted(
        interface.name for interface in Path("/sys/class/net").glob("*")
        if (interface / "device").exists()
    ))
    if physical:
        return physical
    return tuple(sorted({
        fields[0] for line in read_text("/proc/net/route").splitlines()[1:]
        if len(fields := line.split()) > 1 and fields[1] == "00000000"
    }))


def network_counters():
    selected = network_interfaces()
    rx = tx = found = 0
    for line in read_text("/proc/net/dev").splitlines()[2:]:
        name, _, row = line.partition(":")
        if name.strip() in selected:
            fields = row.split()
            rx += int(fields[0])
            tx += int(fields[8])
            found += 1
    return (rx, tx) if found == len(selected) and found else (None, None)


@lru_cache(maxsize=4)
def disk_devices(workspace):
    device = os.stat(workspace).st_dev
    ident = os.major(device), os.minor(device)
    try:
        block = Path(f"/sys/dev/block/{ident[0]}:{ident[1]}").resolve(strict=True)
    except OSError:
        return ident, None, None
    physical = block.parent if (block / "partition").exists() else block
    return ident, block.name, physical.name


def temperatures():
    readings = {}
    for sensor in Path("/sys/class/hwmon").glob("hwmon*"):
        name = read_text(sensor / "name")
        for reading in sensor.glob("temp*_input"):
            value = integer_file(reading)
            if value is not None and name:
                readings[f"{name}/{reading.stem}"] = value / 1000
    return readings


def smart_snapshot(physical):
    if physical != "sda":
        return {}
    try:
        snapshot = json.loads(SMART_PATH.read_text())
        if not 0 <= time.time() - snapshot["time"] < SMART_MAX_AGE:
            return {}
        return snapshot
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def sample(workspace):
    cpu_line = read_text("/proc/stat").splitlines()
    cpu = list(map(int, cpu_line[0].split()[1:9])) if cpu_line else []
    memory = {}
    for line in read_text("/proc/meminfo").splitlines():
        key, *fields = line.split()
        if key in ("MemAvailable:", "MemTotal:", "SwapTotal:", "SwapFree:"):
            memory[key.rstrip(":")] = int(fields[0]) * 1024
    vmstat = dict(line.split() for line in read_text("/proc/vmstat").splitlines())
    ident, partition, physical = disk_devices(workspace)
    disk_id = list(map(str, ident))
    disk = next(
        (line.split() for line in read_text("/proc/diskstats").splitlines()
         if line.split()[:2] == disk_id),
        None,
    )
    thermals = temperatures()
    cpu_temp = next((thermals[key] for key in ("coretemp/temp1_input", "k10temp/temp1_input",
                                             "zenpower/temp1_input") if key in thermals), None)
    smart = smart_snapshot(physical)
    ssd_temp = smart.get("temperature_c")
    if ssd_temp is None and physical:
        device = Path(f"/sys/class/block/{physical}/device").resolve()
        for sensor in Path("/sys/class/hwmon").glob("hwmon*"):
            if (sensor / "device").resolve() == device:
                value = integer_file(sensor / "temp1_input")
                if value is not None:
                    ssd_temp = value / 1000
                    break
    rx, tx = network_counters()
    uptime = read_text("/proc/uptime").split()
    return {
        "time": timestamp(),
        "epoch": time.time(),
        "cpu_model": cpu_model(),
        "cpu_total_ticks": sum(cpu) if len(cpu) >= 5 else None,
        "cpu_idle_ticks": cpu[3] + cpu[4] if len(cpu) >= 5 else None,
        "cpu_temperature_c": cpu_temp,
        "load1": os.getloadavg()[0],
        "uptime_seconds": float(uptime[0]) if uptime else None,
        "disk_free_bytes": shutil.disk_usage(workspace).free,
        "disk_read_bytes": int(disk[5]) * 512 if disk else None,
        "disk_write_bytes": int(disk[9]) * 512 if disk else None,
        "disk_busy_ms": int(disk[12]) if disk else None,
        "ssd_temperature_c": ssd_temp,
        "smart_crc_errors": smart.get("crc_errors"),
        "smart_time": smart.get("time"),
        "fs_errors": integer_file(f"/sys/fs/ext4/{partition}/errors_count") if partition else None,
        "oom_kills": int(vmstat["oom_kill"]) if "oom_kill" in vmstat else None,
        "swap_pages_in": int(vmstat["pswpin"]) if "pswpin" in vmstat else None,
        "swap_pages_out": int(vmstat["pswpout"]) if "pswpout" in vmstat else None,
        "network_rx_bytes": rx,
        "network_tx_bytes": tx,
        "temperatures_c": thermals,
        **memory,
    }


def storage_error(since):
    if not shutil.which("journalctl"):
        return ""
    result = subprocess.run(
        ["journalctl", "-k", "-b", "--no-pager", "-q", f"--since=@{since}",
         "--grep", STORAGE_ERROR, "-n", "1", "-o", "cat"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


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
    journal_start = int(time.time())
    initial = sample(workspace)
    minimum_free = 100 * GIB if stage == "src-fetch" else DISK_FLOOR
    if initial["disk_free_bytes"] < minimum_free:
        report = f"{timestamp()} exit=1 (requires {minimum_free // GIB} GiB free before starting)"
        status_path.write_text(report + "\n")
        print(report, file=sys.stderr)
        return 1
    with stage_log.open("a") as log, (logs / f"{stage}.metrics.jsonl").open("a") as metrics:
        print(f"[{timestamp()}] {shlex.join(command)}", file=log, flush=True)
        print(f"Logs: {stage_log}", flush=True)
        child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        status_path.write_text(f"running since {timestamp()}\n")
        reason = ""
        code = 1
        result = None
        try:
            while True:
                now = sample(workspace)
                print(json.dumps(now), file=metrics, flush=True)
                if now["disk_free_bytes"] < DISK_FLOOR:
                    reason = "free disk dropped below 35 GiB"
                    break
                if error := storage_error(journal_start):
                    print(f"Kernel storage event: {error}", file=log, flush=True)
                    reason = "kernel reported a storage I/O or SATA link error"
                    break
                if (now["oom_kills"] is not None and initial["oom_kills"] is not None
                        and now["oom_kills"] > initial["oom_kills"]):
                    reason = "system OOM kill detected"
                    break
                if result is not None:
                    code = result if result >= 0 else 128 - result
                    break
                try:
                    result = child.wait(timeout=SAMPLE_SECONDS)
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
