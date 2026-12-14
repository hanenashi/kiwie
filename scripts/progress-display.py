#!/usr/bin/env python3
"""Live Chromium worker status and a tmux-friendly log stream."""

from collections import deque
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time

from monitor import ATA_ERROR, FS_ERROR, GIB, OOM_ERROR, read_text, sample

STAGES = (
    ("src-fetch", "Chromium source download"),
    ("src-checkout", "Chromium checkout"),
    ("depot_tools-fetch", "depot_tools download"),
    ("depot_tools-checkout", "depot_tools checkout"),
    ("sync", "Android dependency sync"),
    ("hooks", "Toolchain setup"),
    ("bootstrap", "depot_tools Python bootstrap"),
    ("gn", "GN generation"),
    ("compile", "ARM64 APK compilation"),
)
MIB = 1024**2
REFRESH = 3
COUNTERS = {"smart_crc_errors": "SMART CRC", "fs_errors": "Filesystem errors", "oom_kills": "OOM kills"}
COLORS = {"green": "32", "yellow": "33", "red": "1;31", "grey": "90"}
JOURNAL_FILTER = f"{ATA_ERROR}|{FS_ERROR}|{OOM_ERROR}"
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
JOB = re.compile(r"^\s*\[\s*(\d+)\s*/\s*(\d+)(?:[\s,;][^\]]*)?\]\s*(.*)")
DEPENDENCY = re.compile(r"\b(?:src(?:/[\w.+@-]+)+|https?://[^\s'\"]+)")
COMPILE_ACTION = re.compile(r"\b(?:CXX|CC|LINK|SOLINK|JAVAC|ACTION|DEX|R8)\b")
SYNC_LINE = re.compile(r"syncing projects|running .* in |fetch|clon|download|cipd|ensuring", re.I)
STATUS_TIME = re.compile(r"(\d{4}-\d\d-\d\dT\S+)")
ELAPSED = re.compile(r"elapsed_seconds=(\d+)")


def current_stage(logs):
    candidates = []
    for stage, label in STAGES:
        status_path = logs / f"{stage}.status"
        try:
            candidates.append((status_path.stat().st_mtime_ns, stage, label, status_path.read_text().strip()))
        except FileNotFoundError:
            continue
    if not candidates:
        return None, "Waiting for build", ""
    _, stage, label, status = max(candidates)
    return stage, label, status


def stage_times(status):
    match = STATUS_TIME.search(status)
    if not match:
        return None, None
    try:
        stamp = datetime.fromisoformat(match[1]).timestamp()
    except ValueError:
        return None, None
    duration = ELAPSED.search(status)
    return (stamp - int(duration[1]), stamp) if duration else (stamp, None)


def last_bytes(path, limit=65536):
    try:
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - limit))
            return stream.read(limit).decode(errors="replace")
    except FileNotFoundError:
        return ""


def safe_line(line):
    line = ANSI.sub("", line)
    return re.sub(r"(https?://[^\s?#]+)\?[^\s]+", r"\1?[redacted]", line)


def delta(now, old, key):
    a, b = now.get(key), old.get(key)
    return a - b if a is not None and b is not None and a >= b else None


def show_number(value, pattern):
    return "—" if value is None else format(value, pattern)


def duration(seconds):
    if seconds is None:
        return "—"
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def recent_stage_activity(logs, stage, started):
    previous = {}
    activity = None
    for line in last_bytes(logs / f"{stage}.metrics.jsonl").splitlines():
        try:
            point = json.loads(line)
            epoch = point.get("epoch") or datetime.fromisoformat(point["time"]).timestamp()
        except (ValueError, KeyError, TypeError):
            continue
        if started is not None and epoch < started - 1:
            continue
        traffic = delta(point, previous, "network_rx_bytes") or 0
        written = delta(point, previous, "disk_write_bytes") or 0
        if traffic >= 256 * 1024 or written >= 4 * MIB:
            activity = epoch
        previous = point
    return activity


class BuildProgress:
    def __init__(self, logs):
        self.logs = logs
        self.key = None
        self.revision = None
        self.activity = ""
        self.last_activity = None
        self.count = self.total = None
        self.observations = deque()

    def update(self, stage, started, now, traffic):
        key = stage, started
        if key != self.key:
            self.__init__(self.logs)
            self.key = key
            self.last_activity = recent_stage_activity(self.logs, stage, started) if stage == "sync" else None
        if stage is None:
            return
        path = self.logs / f"{stage}.log"
        try:
            stat = path.stat()
        except FileNotFoundError:
            return
        revision = stat.st_mtime_ns, stat.st_size
        if revision != self.revision:
            self.revision = revision
            action = ""
            for line in reversed(last_bytes(path).splitlines()):
                line = safe_line(line)
                if stage == "compile" and (job := JOB.match(line)):
                    count, total = int(job[1]), int(job[2])
                    if 0 <= count <= total and total > 0:
                        if self.count != count:
                            self.last_activity = now if self.count is not None else stat.st_mtime
                            if self.count is not None and count < self.count:
                                self.observations.clear()
                        self.count, self.total = count, total
                        self.activity = action or job[3]
                        break
                if stage == "compile" and not action and COMPILE_ACTION.search(line):
                    action = line
                if stage == "sync" and SYNC_LINE.search(line):
                    dep = DEPENDENCY.search(line)
                    if dep:
                        if self.activity != dep[0]:
                            self.last_activity = max(self.last_activity or 0, stat.st_mtime)
                        self.activity = dep[0]
                        break
            if stage == "compile" and action and self.count is None:
                self.activity = action
        if stage == "sync" and traffic is not None and traffic >= 256 * 1024:
            self.last_activity = now
        if self.count is not None:
            self.observations.append((now, self.count))
            while len(self.observations) > 1 and now - self.observations[0][0] > 180:
                self.observations.popleft()

    def rate_and_eta(self):
        if len(self.observations) < 2:
            return None, None
        start, first = self.observations[0]
        end, last = self.observations[-1]
        if end - start < 45:
            return None, None
        rate = (last - first) * 60 / (end - start)
        return rate, (self.total - last) * 60 / rate if rate > 0 else None


class HardwareWatch:
    def __init__(self, logs, pipeline_start):
        self.path = logs / "hardware-events.jsonl"
        self.state_path = logs / "dashboard-state.json"
        try:
            self.state = json.loads(self.state_path.read_text())
        except (OSError, ValueError):
            self.state = {}
        boot = read_text("/proc/sys/kernel/random/boot_id")
        if self.state.get("boot") != boot or self.state.get("pipeline") != pipeline_start:
            self.state = {"boot": boot, "pipeline": pipeline_start}
        self.counters = self.state.setdefault("counters", {})
        self.alerts = self.state.setdefault("alerts", {})
        self.historical = self.state.setdefault("historical", {})
        self.resources = {}
        self.logging_error = False
        self.pipeline_start = pipeline_start
        self.dirty = True
        self.reader = self.start_journal()
        self.journal_buffer = b""

    def start_journal(self):
        if not shutil.which("journalctl"):
            return None
        base = ["journalctl", "-k", "-b", "-q", "--no-pager", "-o", "json"]
        try:
            check = subprocess.run([*base, "-n", "1"], capture_output=True, timeout=3, check=False)
            if check.returncode != 0 or not check.stdout.strip():
                return None
            cursor = self.state.get("journal_cursor")
            start = [f"--after-cursor={cursor}"] if cursor else []
            reader = subprocess.Popen(
                [*base, "--no-tail", "--follow", *start, "--grep", JOURNAL_FILTER],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        os.set_blocking(reader.stdout.fileno(), False)
        return reader

    def close(self):
        if self.reader and self.reader.poll() is None:
            self.reader.terminate()
            try:
                self.reader.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.reader.kill()
                self.reader.wait()

    def record(self, key, detail, level, epoch, *, historical=False, latch=True):
        payload = {"time": datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds"),
                   "type": key, "level": level, "detail": detail, "historical": historical}
        if historical:
            self.historical[key] = self.historical.get(key, 0) + 1
        elif latch:
            alert = self.alerts.setdefault(key, {"count": 0})
            alert.update(detail=detail, count=alert["count"] + 1, time=payload["time"])
        try:
            with self.path.open("a") as file:
                print(json.dumps(payload), file=file)
        except OSError:
            self.logging_error = True
        self.dirty = True

    def read_journal(self, now):
        if not self.reader:
            return
        try:
            self.journal_buffer += os.read(self.reader.stdout.fileno(), 65536)
        except BlockingIOError:
            return
        *records, self.journal_buffer = self.journal_buffer.split(b"\n")
        for line in records:
            try:
                entry = json.loads(line)
                epoch = int(entry.get("__REALTIME_TIMESTAMP", now * 1e6)) / 1e6
                message = entry["MESSAGE"]
                if not isinstance(message, str):
                    continue
            except (ValueError, TypeError, KeyError):
                continue
            if cursor := entry.get("__CURSOR"):
                self.state["journal_cursor"] = cursor
                self.dirty = True
            if re.search(ATA_ERROR, message, re.I):
                kind = "SATA link reset" if "resetting link" in message else "ATA/SATA error"
            elif re.search(OOM_ERROR, message, re.I):
                kind = "Kernel OOM"
            else:
                kind = "Filesystem / disk I/O error"
            self.record(kind, safe_line(message), "critical", epoch,
                        historical=epoch < self.pipeline_start)

    def update(self, reading):
        now = reading["epoch"]
        self.read_journal(now)
        for key, label in COUNTERS.items():
            value = reading.get(key)
            if value is None:
                continue
            old = self.counters.get(key)
            if old is not None and value > old:
                self.record(label, f"{old} → {value} (+{value - old})", "critical", now)
            if old != value:
                self.counters[key] = value
                self.dirty = True

        limits = (
            ("CPU temperature", reading.get("cpu_temperature_c"), 85, 95, "°C", False),
            ("SSD temperature", reading.get("ssd_temperature_c"), 60, 70, "°C", False),
            ("Disk free", reading["disk_free_bytes"] / GIB, 60, 35, " GiB", True),
            ("Swap used", used_percent(reading.get("SwapTotal"), reading.get("SwapFree")),
             25, 75, "%", False),
        )
        for name, value, warning, critical, unit, low in limits:
            previous = self.resources.get(name)
            level = None
            if value is not None:
                if (value <= critical if low else value >= critical):
                    level = "critical"
                elif (value <= warning if low else value >= warning):
                    level = "warning"
            if level:
                message = f"{name} {value:.0f}{unit}"
                self.resources[name] = level, message
                if not previous or previous[0] != level:
                    self.record(name, message, level, now, latch=(level == "critical"))
            else:
                self.resources.pop(name, None)
        if self.dirty:
            temp = self.state_path.with_name(f".{self.state_path.name}.{os.getpid()}")
            try:
                temp.write_text(json.dumps(self.state) + "\n")
                temp.replace(self.state_path)
            except OSError:
                self.logging_error = True
            self.dirty = False

    def rows(self, reading):
        rows = []
        if self.alerts:
            alerts = [
                f"{key} ({value['detail']})" if key in COUNTERS.values() else f"{key} ({value['count']})"
                for key, value in self.alerts.items()
            ]
            rows.append(("red", "HARDWARE  Critical   " + " | ".join(alerts)))
        elif self.reader and self.reader.poll() is None:
            rows.append(("green", "HARDWARE  No new kernel faults observed"))
        else:
            rows.append(("grey", "HARDWARE  Kernel journal unavailable"))
        if self.logging_error:
            rows.append(("red", "HARDWARE  Diagnostic log write failed"))
        current = [detail for _, detail in self.resources.values()]
        if current:
            rows.append(("yellow", "Resources  " + " | ".join(current)))
        old = ", ".join(f"{label} {count}" for label, count in self.historical.items())
        if old:
            rows.append(("grey", f"Earlier this boot  {old}"))
        crc = reading.get("smart_crc_errors")
        checks = [f"CRC lifetime {crc}" if crc is not None else "CRC unavailable",
                  f"FS counter {reading['fs_errors']}" if reading.get("fs_errors") is not None else "FS counter unavailable",
                  f"OOM this boot {reading['oom_kills']}" if reading.get("oom_kills") is not None else "OOM counter unavailable"]
        rows.append(("grey", "Counters  " + " | ".join(checks)))
        return rows


def used_percent(total, free):
    return (total - free) * 100 / total if total and free is not None else None


def memory_line(label, reading, total_key, free_key):
    total, free = reading.get(total_key), reading.get(free_key)
    if total is None or free is None:
        return f"{label}  unavailable", "grey"
    used = f"{(total - free) / GIB:.1f} / {total / GIB:.1f} GiB"
    percentage = used_percent(total, free)
    return f"{label}  {used}" + (f" ({percentage:.0f}%)" if percentage is not None else ""), None


def rate_line(reading, previous, first, second):
    seconds = reading["epoch"] - previous.get("epoch", reading["epoch"])
    return tuple(
        value / MIB / seconds if seconds > 0 and (value := delta(reading, previous, key)) is not None else None
        for key in (first, second)
    )


def stage_network_baseline(logs, stage, started, reading):
    if started is not None and stage:
        try:
            with (logs / f"{stage}.metrics.jsonl").open() as file:
                for line in file:
                    try:
                        data = json.loads(line)
                        epoch = data.get("epoch") or datetime.fromisoformat(data["time"]).timestamp()
                        if epoch > started + 15:
                            break
                        if epoch >= started - 2 and data.get("network_rx_bytes") is not None:
                            return {**data, "partial": False}
                    except (ValueError, KeyError, TypeError):
                        continue
        except FileNotFoundError:
            pass
    return {key: reading.get(key) for key in ("network_rx_bytes", "network_tx_bytes")} | {"partial": True}


def resource_guard_row(logs, started, active):
    if started is None:
        return None
    try:
        guard = json.loads((logs / "resource-guard.json").read_text())
        guard_started = stage_times(guard["build_started"])[0]
        if guard_started is None or abs(guard_started - started) >= 2:
            return None
        if guard["state"] == "stop requested":
            return "red", "HARDWARE  Resource stop · " + guard["message"]
        if active and guard["state"] == "armed":
            proc = Path("/proc") / str(guard["watcher_pid"]) / "cmdline"
            if b"watch-resources" in proc.read_bytes().split(b"\0"):
                return "green", "Resource stop guard armed"
        if active:
            return "grey", "Resource stop guard unavailable"
    except (OSError, ValueError, KeyError, TypeError):
        if active:
            return "grey", "Resource stop guard unavailable"
    return None


def render(rows):
    size = shutil.get_terminal_size((100, 18))
    if size.lines < len(rows):
        important = [row for row in rows if row[1].startswith(("HARDWARE", "Resources", "SHUTDOWN"))]
        rest = [row for row in rows if row not in important]
        rows = rest[:1] + important + rest[1:]
    screen = []
    for color, line in rows[:size.lines]:
        text = line[:size.columns]
        screen.append(f"\033[{COLORS[color]}m{text}\033[0m" if color else text)
    sys.stdout.write("\033[H\033[2J" + "\n".join(screen))
    sys.stdout.flush()


def show_status(workspace):
    logs = workspace / "logs"
    show_shutdown = socket.gethostname().split(".")[0] == "kurobuild"
    try:
        pipeline_start = stage_times((logs / "src-checkout.status").read_text())[0]
    except FileNotFoundError:
        pipeline_start = None
    _, _, initial_status = current_stage(logs)
    pipeline_start = pipeline_start or stage_times(initial_status)[0] or time.time()
    health = HardwareWatch(logs, pipeline_start)
    progress = BuildProgress(logs)
    previous = {}
    try:
        while True:
            stage, label, status = current_stage(logs)
            started, finished = stage_times(status)
            active = started is not None and finished is None
            reading = sample(workspace)
            now = reading["epoch"]
            traffic = delta(reading, previous, "network_rx_bytes") or 0
            written = delta(reading, previous, "disk_write_bytes") or 0
            progress.update(stage, started, now, max(traffic, written if written >= 4 * MIB else 0) if active else None)
            health.update(reading)
            old_start = health.state.get("net_started")
            same_start = old_start == started or (
                old_start is not None and started is not None and abs(old_start - started) < 2
            )
            if "net_baseline" not in health.state or health.state.get("net_stage") != stage or not same_start:
                health.state["net_stage"] = stage
                health.state["net_started"] = started
                health.state["net_baseline"] = stage_network_baseline(logs, stage, started, reading)
                health.state.pop("net_end", None)
                health.dirty = True
            if not active and "net_end" not in health.state:
                health.state["net_end"] = {key: reading.get(key) for key in ("network_rx_bytes", "network_tx_bytes")}
                health.dirty = True
            baseline = health.state["net_baseline"]
            net_reading = reading if active else health.state["net_end"]
            rx, tx = rate_line(reading, previous, "network_rx_bytes", "network_tx_bytes")
            disk_r, disk_w = rate_line(reading, previous, "disk_read_bytes", "disk_write_bytes")
            total_ticks = delta(reading, previous, "cpu_total_ticks")
            idle_ticks = delta(reading, previous, "cpu_idle_ticks")
            cpu = None
            if total_ticks and idle_ticks is not None and idle_ticks <= total_ticks:
                cpu = 100 * (total_ticks - idle_ticks) / total_ticks
            previous = reading
            dl, ul = (delta(net_reading, baseline, key) for key in ("network_rx_bytes", "network_tx_bytes"))
            now_text = datetime.fromtimestamp(now, timezone.utc).strftime("%H:%M:%S UTC")
            end = finished or now
            stage_color = "green" if active or "exit=0 " in status else ("red" if "exit=" in status else "grey")
            rows = [
                (None, f"KUROBUILD | KIWIE | Chromium Android ARM64    {now_text}"),
                (stage_color, f"Stage  {label}    {duration(end - started if started else None)}"
                              f"    Pipeline {duration(end - pipeline_start)}"),
                ("grey" if cpu is None or reading.get("cpu_temperature_c") is None else None,
                 f"CPU    {reading.get('cpu_model') or 'unavailable'}"
                 f"  |  {show_number(cpu, '.0f')}%  |  {show_number(reading.get('cpu_temperature_c'), '.0f')}°C"),
                (None, f"System load  {reading['load1']:.2f} (1 min)    Uptime {duration(reading.get('uptime_seconds'))}"),
            ]
            ram, ram_color = memory_line("RAM", reading, "MemTotal", "MemAvailable")
            swap, swap_color = memory_line("Swap", reading, "SwapTotal", "SwapFree")
            rows.extend([
                (ram_color or swap_color, f"{ram}    {swap}"),
                ("grey" if reading.get("ssd_temperature_c") is None else None,
                 f"SSD    {reading['disk_free_bytes'] / GIB:.0f} GiB free"
                       f"  |  {show_number(reading.get('ssd_temperature_c'), '.0f')}°C"
                       f"  |  R/W {show_number(disk_r, '.1f')} / {show_number(disk_w, '.1f')} MiB/s"),
                (None if active and rx is not None else "grey",
                 f"Net    {show_number(rx if active else None, '.1f')} down / "
                 f"{show_number(tx if active else None, '.1f')} up MiB/s"
                 f"  |  {show_number(None if dl is None else dl / GIB, '.2f')} / "
                 f"{show_number(None if ul is None else ul / GIB, '.2f')} GiB "
                 f"{'since display attached' if baseline['partial'] else 'this stage'}"),
            ])
            if stage == "compile" and progress.total is not None:
                width = min(36, max(8, shutil.get_terminal_size().columns - 42))
                fraction = progress.count / progress.total
                filled = int(width * fraction)
                steps = "#" * filled + "-" * (width - filled)
                rate, eta = progress.rate_and_eta()
                rows.extend([
                    ("green", f"Tasks  [{steps}]  {progress.count:,}/{progress.total:,}  {fraction:.1%}"),
                    (None, f"Rate   {show_number(rate, '.1f')} tasks/min    ETA {duration(eta)}"),
                    (None if progress.activity else "grey", f"Work   {progress.activity or 'unavailable'}"),
                ])
            elif stage == "compile":
                rows.append(("grey", "Tasks  Waiting for compiler task counts"))
            elif stage == "sync":
                activity = progress.activity or "waiting for dependency detail"
                idle = (duration(end - progress.last_activity) + " ago"
                        if progress.last_activity else "unavailable")
                rows.append((None, f"Sync   {activity}  |  Last activity {idle}"))
            rows.extend(health.rows(reading))
            if stage == "compile" and (guard := resource_guard_row(logs, started, active)):
                rows.append(guard)
            if show_shutdown:
                rows.append(("yellow", "SHUTDOWN  Ctrl+b → S (Shift+s) → y → sudo password"))
            rows.append((None, "BUILD LOG  |  PgUp or mouse wheel: scroll  ·  q: live  ·  Ctrl+b then d: detach"))
            render(rows)
            time.sleep(REFRESH)
    finally:
        health.close()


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
                    print(safe_line(line), flush=True)
                position = stream.tell()
        except FileNotFoundError:
            pass
        time.sleep(1)


def interrupt(_signum, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    command, path = sys.argv[1:]
    try:
        (show_status if command == "dashboard" else follow)(Path(path))
    except KeyboardInterrupt:
        pass
