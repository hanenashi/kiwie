#!/usr/bin/env python3
"""Run a build stage, sample Linux worker resources, and preserve its exit status."""

import datetime
import fcntl
from functools import lru_cache
import json
import os
from pathlib import Path
import select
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
GUARD_SAMPLE_SECONDS = 5
GUARD_SUSTAIN_SECONDS = 30
CPU_STOP_C = 90
CPU_URGENT_C = 95
SSD_URGENT_C = 70
MEMORY_STOP_BYTES = 1536 * 1024**2
MEMORY_URGENT_BYTES = 768 * 1024**2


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


class ResourceLimits:
    def __init__(self):
        self.since = {}

    def stop_reason(self, reading, now):
        cpu = reading.get("cpu_temperature_c")
        ssd = reading.get("ssd_temperature_c")
        memory = reading.get("MemAvailable")
        mib = 1024**2
        if cpu is not None and cpu >= CPU_URGENT_C:
            return f"CPU package {cpu:g} °C reached the {CPU_URGENT_C} °C stop limit"
        if ssd is not None and ssd >= SSD_URGENT_C:
            return f"SSD {ssd:g} °C reached the {SSD_URGENT_C} °C stop limit"
        if memory is not None and memory <= MEMORY_URGENT_BYTES:
            return f"Available RAM {memory / mib:.0f} MiB reached the {MEMORY_URGENT_BYTES // mib} MiB stop limit"

        conditions = {
            "cpu": cpu is not None and cpu >= CPU_STOP_C,
            "ram": memory is not None and memory <= MEMORY_STOP_BYTES,
        }
        for name, active in conditions.items():
            if not active:
                self.since.pop(name, None)
                continue
            start = self.since.setdefault(name, now)
            if now - start >= GUARD_SUSTAIN_SECONDS:
                if name == "cpu":
                    return f"CPU package at or above {CPU_STOP_C} °C for {GUARD_SUSTAIN_SECONDS} seconds"
                return f"Available RAM at or below {MEMORY_STOP_BYTES // mib} MiB for {GUARD_SUSTAIN_SECONDS} seconds"
        return ""


def is_build_coordinator(proc, workspace):
    try:
        if proc.stat().st_uid != os.getuid():
            return False
        argv = (proc / "cmdline").read_bytes().rstrip(b"\0").split(b"\0")
        name = Path(os.fsdecode(argv[0])).name
        if name not in ("siso", "ninja") or b"chrome_public_apk" not in argv:
            return False
        if name == "siso" and b"ninja" not in argv:
            return False
        index = argv.index(b"-C")
        if argv[index + 1] != b"out/KiwieBaseline":
            return False
        cwd = (proc / "cwd").resolve(strict=True)
        return cwd in (workspace / "src", workspace / "src/out/KiwieBaseline")
    except (OSError, ValueError, IndexError):
        return False


def open_coordinator(workspace):
    candidates = [
        proc for proc in Path("/proc").glob("[0-9]*")
        if is_build_coordinator(proc, workspace)
    ]
    if len(candidates) != 1:
        return None
    proc = candidates[0]
    pid = int(proc.name)
    try:
        fd = os.pidfd_open(pid)
    except ProcessLookupError:
        return None
    if not is_build_coordinator(proc, workspace) or select.select([fd], [], [], 0)[0]:
        os.close(fd)
        return None
    return pid, fd


def request_compile_interrupt(workspace, pid, fd):
    """Share one SIGINT per coordinator between the guard and console."""
    marker = workspace / "logs/compile-interrupt.lock"
    with marker.open("a+") as record:
        fcntl.flock(record, fcntl.LOCK_EX)
        stat = read_text(Path(f"/proc/{pid}/stat"))
        if not stat or select.select([fd], [], [], 0)[0]:
            return False
        started = stat.rsplit(")", 1)[1].split()[19]
        key = f"{read_text(Path('/proc/sys/kernel/random/boot_id'))} {pid} {started}"
        record.seek(0)
        if record.read().strip() == key:
            return False
        try:
            signal.pidfd_send_signal(fd, signal.SIGINT)
        except ProcessLookupError:
            return False
        record.seek(0)
        record.truncate()
        print(key, file=record, flush=True)
        return True


def guard_report(logs, build_started, state, message, target=None):
    record = {
        "time": timestamp(),
        "build_started": build_started,
        "state": state,
        "message": message,
        "watcher_pid": os.getpid(),
        "coordinator_pid": target,
    }
    try:
        state_path = logs / "resource-guard.json"
        temp = logs / f".resource-guard.{os.getpid()}.json"
        temp.write_text(json.dumps(record) + "\n")
        temp.replace(state_path)
        with (logs / "resource-guard.log").open("a") as log:
            print(f"{record['time']} {state}: {message}", file=log)
    except OSError as error:
        print(f"Could not persist resource guard event: {error}", file=sys.stderr)
    print(f"{record['time']} {state}: {message}", flush=True)


def watch_resources(workspace):
    workspace = workspace.resolve()
    logs = workspace / "logs"
    status = logs / "compile.status"
    with (logs / "resource-guard.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            build_started = read_text(status)
            if not build_started.startswith("running since "):
                return 0
            if coordinator := open_coordinator(workspace):
                break
            time.sleep(1)
        else:
            guard_report(logs, build_started, "unavailable", "No matching Siso or Ninja coordinator")
            return 1

        pid, fd = coordinator
        try:
            guard_report(logs, build_started, "armed", f"Watching build coordinator {pid}", pid)
            limits = ResourceLimits()
            while not select.select([fd], [], [], 0)[0]:
                if read_text(status) != build_started:
                    break
                reading = sample(workspace)
                if reason := limits.stop_reason(reading, time.monotonic()):
                    if request_compile_interrupt(workspace, pid, fd):
                        guard_report(logs, build_started, "stop requested", reason, pid)
                    select.select([fd], [], [])
                    return 0
                if select.select([fd], [], [], GUARD_SAMPLE_SECONDS)[0]:
                    break
            guard_report(logs, build_started, "ended", "Build coordinator exited", pid)
            return 0
        finally:
            os.close(fd)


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
        guard = None
        if stage == "compile":
            try:
                guard = subprocess.Popen(
                    [sys.executable, str(Path(__file__).resolve()), "watch-resources", str(workspace)],
                    stdout=log, stderr=subprocess.STDOUT,
                )
            except OSError as error:
                print(f"Could not start resource guard: {error}", file=log, flush=True)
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
            if guard is not None:
                try:
                    guard.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    guard.terminate()
                    guard.wait()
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
    if len(sys.argv) == 3 and sys.argv[1] == "watch-resources":
        try:
            sys.exit(watch_resources(Path(sys.argv[2])))
        except KeyboardInterrupt:
            sys.exit(130)
    sys.exit(run(Path(sys.argv[1]), sys.argv[2], sys.argv[3:]))
