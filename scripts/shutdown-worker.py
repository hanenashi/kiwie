#!/usr/bin/env python3
"""Wait for the Chromium worker to stop, then request a normal poweroff."""

import fcntl
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import time

from monitor import open_coordinator, request_compile_interrupt, timestamp


def shutdown(workspace, poweroff, timeout=120):
    def report(message):
        with (workspace / "logs/shutdown.log").open("a") as log:
            print(f"{timestamp()} {message}", file=log)
        print(message, flush=True)

    deadline = time.monotonic() + timeout
    reported_wait = False
    report("Graceful shutdown requested.")
    try:
        with (workspace / "worker.lock").open("a") as lock:
            while (remaining := deadline - time.monotonic()) > 0:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    idle = True
                except BlockingIOError:
                    idle = False

                if coordinator := open_coordinator(workspace):
                    pid, fd = coordinator
                    try:
                        report("Waiting for Siso or Ninja to save incremental state.")
                        request_compile_interrupt(workspace, pid, fd)
                        if not select.select([fd], [], [], remaining)[0]:
                            break
                    finally:
                        os.close(fd)
                    continue

                if idle:
                    report("Workspace is idle. Requesting normal system poweroff.")
                    result = poweroff()
                    if result:
                        report(f"Poweroff request failed with exit {result}.")
                    return result

                if not reported_wait:
                    report("Waiting for the active worker stage to finish.")
                    reported_wait = True
                time.sleep(min(1, remaining))
    except KeyboardInterrupt:
        report("Shutdown cancelled.")
        return 130
    report("Worker is still busy. Poweroff cancelled.")
    return 1


def main(workspace):
    if socket.gethostname().split(".")[0] != "kurobuild":
        raise SystemExit("The dashboard shutdown action is only for Kurobuild.")
    print("Authorize Kurobuild poweroff in this terminal.", flush=True)
    if result := subprocess.call(["sudo", "-v"]):
        return result
    return shutdown(workspace.resolve(), lambda: subprocess.call(
        ["sudo", "-n", "/usr/bin/systemctl", "poweroff"]
    ))


if __name__ == "__main__":
    try:
        status = main(Path(sys.argv[1]))
    except KeyboardInterrupt:
        status = 130
    except OSError as error:
        print(f"Shutdown failed: {error}", file=sys.stderr)
        status = 1
    if status:
        try:
            input("Press Enter to return to the dashboard.")
        except (EOFError, KeyboardInterrupt):
            pass
    sys.exit(status)
