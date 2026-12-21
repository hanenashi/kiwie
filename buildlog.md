# KIWIE baseline build log

Times use UTC. This log records verified observations and intended next stages
separately. Full output and resource samples stay outside Git. This run's sync and SATA
fault evidence were copied to Beechan under `~/kiwie-evidence/kurobuild-2026-12-14`.

## 2026-12-14

| Time | Result |
| --- | --- |
| 02:44–02:46 | Beechan verified a fresh SSH session using its existing key and the saved host key. Inventoried CPU, RAM, firmware-visible board, disks, swap, filesystem, kernel and temperatures. See [hardware.md](hardware.md). |
| 02:47–02:50 | Ran the Kurobuild provisioning script through the owner's authorized terminal. Refreshed APT, installed outstanding eligible updates and worker tools, installed Tailscale 1.106.5, masked sleep targets, and configured approximately 20 GiB swap. Rechecked SSH from a separate connection after disabling password and keyboard-interactive authentication. APT initially held `fwupd` back because the update required a new dependency. AppArmor requested a reboot. |
| 02:48–02:52 | Downloaded the primary tree in detached tmux using `git fetch --depth=1 --no-tags origin refs/tags/159.0.8154.58`. Checked out `dddaafb376caed960222ec039fe068737c3bb2db` and shallow-fetched depot_tools at `d0eecf0083822e749af55b64cdb0cd18e4c85520`. Bootstrap succeeded in 4 min 16 sec. The primary Git data occupied 1.5 GiB. |
| 02:50 | Started Tailscale device enrollment. The operator-controlled terminal holds the one-time browser link. Collected SMART attributes. The SSD passed the overall threshold check and reported pending and uncorrectable sectors. |
| 02:54–02:57 | Ran Chromium's `build/install-build-deps.sh --no-prompt --no-chromeos-fonts`. Ubuntu packages and locales installed successfully. The SMART short test completed without error, and the ATA error log reported zero errors. Rechecked the effective SSH configuration. |
| 02:57–02:58 | Started guarded Android dependency sync in the detached `kiwie-build` session, with hooks queued after a successful sync. Completed `apt-get --no-remove dist-upgrade` for `fwupd` and its new library. |
| 03:05–03:06 | Kernel reported a SATA interface fault and queued-write bus errors, then reset the root SSD link. Stopped gclient at 565 seconds with exit 130. Checkout, logs and dependencies already received remain on disk. |
| 03:07 | Started the extended SMART self-test. Updated the stage monitor to stop on SATA link or filesystem I/O faults when the kernel journal is readable. Verified the new guard against the real journal event. |
| 03:17 | Extended SMART self-test completed without error. SMART media and CRC counts were unchanged. Beechan still reached Kurobuild by LAN SSH and Tailscale awaited approval. |
| 03:21–03:25 | Verified LAN SSH, swap and daemons after boot. Collected prior and current kernel logs and SMART state. The preceding boot contained one SATA link fault with 11 failed queued writes. The current boot contained no matching events while idle, and ext4 reported zero errors. |
| 03:27–03:29 | After the owner replaced the SATA cable, used a temporary ext4 file to write, flush, read and hash-verify 32 GiB over four direct-I/O passes in 147.6 seconds. Attribute 199 stayed at 70. No new kernel storage errors and zero ext4 errors. Removed the scratch file. Evidence is in the `cable-check` subdirectory on Beechan. |
| 03:30 | Resumed the pinned dependency sync in `kiwie-build` using the existing checkout. Hooks and the two-job standalone APK build are queued behind successful sync. |
| 03:50–03:52 | Android dependency sync and the toolchain hooks both completed successfully. GN then exited with code 1 because the pinned depot_tools Python wrapper could not find `python3_bin_reldir.txt`. Running gclient with depot_tools auto-update disabled had skipped this bootstrap. |
| 03:54 | Started the upstream `ensure_bootstrap` helper on the pinned tools checkout. The build script now initializes that Python wrapper when its marker is missing. Resumed from GN without repeating the sync or hooks. |
| 03:55 | Python bootstrap completed and GN generated 69,519 targets. Siso could not find Dawn's pinned OpenGL registry XML. An audit of 178 pinned Git entries found two repositories with an initialized Git directory and no HEAD after the interrupted checkout. |
| 03:56–03:57 | Fetched and checked out the exact DEPS revisions for ANGLE's VK-GL-CTS and Dawn's OpenGL-Registry. Re-audited all 178 pinned Git checkouts successfully. GN ran again successfully, and the guarded two-job `chrome_public_apk` build started in the same output directory. |
| 04:24 | Siso reported 11,566 of 97,185 tasks complete (11.9%) after 27 min 01 sec. The two-job ARM64 build was still running. See the compilation snapshot below. |
| 08:36–08:37 | Confirmed Siso was running offline with `-local_jobs=2`. Sent one SIGINT to the Siso coordinator and waited for it to exit and release the worker lock. Siso reported 32,584 completed actions and zero failed actions before acknowledging the interrupt. Resumed with `KIWIE_JOBS=4` in the same output directory. |
| 08:43 | Compared nearly five-minute samples before and after the job change. Verified incremental reuse and left the guarded build running with four jobs. |
| 09:08–09:09 | Captured a native-heavy four-job baseline, sent one SIGINT to Siso, and waited for the worker lock to release. Siso reported 4,250 actions completed in that invocation and zero failed actions. Resumed offline at six local jobs using the same workspace, configuration and target. |
| 09:18 | Compared native-heavy windows after excluding startup work. Six jobs produced 45.3 native actions/min versus 32.7 immediately before the restart. Retained six jobs after checking temperatures, RAM, swap and storage health. |
| 09:24 | Attached the graceful resource guard to the active six-job Siso invocation. Verified the existing build process and start time, then confirmed the guard was armed on the console. |
| 12:38–12:39 | The clean upstream ARM64 build exited successfully. Siso reported 26,445 steps in its final six-job invocation. Beechan retrieved the 517,026,219-byte APK and verified its SHA-256. |
| 12:59–13:05 | With owner approval, installed the baseline on Teneichan after verifying its signature and confirming its package was absent. Verified CDP identity and foreground rendering of a local fixture, classic Okoun and Kapybara. |
| 13:00–13:04 | Ran the label-only patch in the retained output tree with six local jobs. The incremental build completed 150 actions in 260 seconds and produced the KIWIE-labeled APK. |

The interrupted sync averaged 13.5% CPU across all logical CPUs. Sampled peak
package temperature was 54 °C, minimum available RAM was 14.39 GiB and peak
swap in use was 1.25 MiB. Free space changed from 412.21 to 395.09 GiB and the
root partition recorded 18.08 GiB written. No OOM kills were observed. The
storage link stopped the experiment before GN or compilation. These
measurements describe the dependency download. Compilation feasibility is still open.

## Successful baseline and name-only rebuild

The clean upstream `chrome_public_apk` target exited 0 at 12:38:41
UTC. The preserved source is Chromium 159.0.8154.58 at
`dddaafb376caed960222ec039fe068737c3bb2db`. The output directory, compiled
objects, `.ninja_log` and Siso state remain on Kurobuild. Beechan holds
separately named verified copies of the two APKs outside Git.

| APK | Label | Size in bytes | SHA-256 |
| --- | --- | ---: | --- |
| Upstream baseline | Chromium | 517,026,219 | `de0cd0146e75875e4b3f0c74afdae6386e4c9eefc3a08e1468d17ce5b0831369` |
| Patch 0001 | KIWIE | 517,026,215 | `84be80a0ed7cd05ea6bf6c876a0c16fafe01aa6583ed431e633fe4af93dc3afb` |

Both APKs declare `org.chromium.chrome`, version name `159.0.8154.58`,
version code `815405804`, and only `arm64-v8a` native libraries. The pinned
SDK's `apksigner` verified APK Signature Scheme v2 with one RSA-2048 signer
and the same certificate SHA-256
`32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0`.
This is the upstream development signing configuration. The APKs share the
same Android install slot. The baseline remains installed on Teneichan.

### Baseline measurements

The three useful compile invocations accumulated **8 h 40 min 49 sec**
of monitor elapsed time across **8 h 41 min 30 sec** wall time. Sync, hooks,
GN and the earlier six-second scheduling failure are excluded.

| Invocation | Active time | Outcome |
| --- | ---: | --- |
| Two jobs | 4 h 39 min 29 sec | 32,584 Siso completions before the planned SIGINT, zero failed actions |
| Four jobs | 31 min 40 sec | 4,250 Siso completions before the planned SIGINT, zero failed actions |
| Six jobs | 3 h 29 min 40 sec | 26,445 Siso steps, exit 0 |

From 3,126 compile samples, peak CPU package temperature was 84 °C, peak
SSD temperature was 40 °C, and peak RAM use was 10.79 GiB. Available RAM
never fell below 4.78 GiB, and swap peaked at 249.5 MiB. Root filesystem
free space fell from 373.90 to 363.08 GiB, with about 11.13 GiB read and
17.04 GiB written at the partition during the compile window. The retained
output tree was about 11 GiB after the incremental experiment.

The post-baseline SMART snapshot showed 18 reallocated, 18 pending and
73 offline uncorrectable sectors, unchanged since the cable check. UDMA
CRC stayed at 70 and the ATA error log count was zero. The ext4 and OOM
counters stayed at zero, and the post-replacement kernel journal showed no
new matching SATA or filesystem errors.

### Result of patch 0001

The only source edit was the Android `app_name` string. The six-job
incremental run took **4 min 20 sec** by the monitor and **4 min 19.25 sec**
in Siso. Its completion log contained **149 ACTION steps and one COPY**.
These covered resources, Java/DEX, lint and packaging, with zero native
compile or link commands. All eight native libraries had identical
SHA-256 hashes across the two APKs, including `libchrome.so`. A SHA-256
comparison of all 4,260 APK ZIP entries found one changed entry,
`resources.arsc`. The GN arguments kept their original checksum and the
package and signer remained identical. [Patch provenance](patches/README.md)

The label rebuild peaked at 8.94 GiB RAM used, 35 MiB swap, 73 °C CPU
package and 40 °C SSD. Root free space was about 362.58 GiB at both ends
of the measurement window. CRC, ext4 errors and OOM counts stayed at
70, zero and zero.

## Compilation snapshot

At 04:24:12 UTC on 2026-12-14, Siso reported 11,566 of 97,185 steps complete
(11.9%). The total changed from 103,327 early in the run as Siso evaluated
dependencies. Task percentage measures completed work items. Task durations
vary, so the percentage alone gives no reliable wall-clock estimate.

Across 163 samples since the 03:57:11 compilation start, the CPU package peaked
at 81 °C and the SSD peaked at 40 °C. Available RAM stayed above 10.5 GiB and
swap usage peaked at 0.5 MiB. Root filesystem free space went from 373.90 to
371.72 GiB. SMART CRC stayed at 70, the ext4 error counter stayed at zero, and
the kernel reported no new SATA, ext4, or OOM events. The APK build was still in
progress at this snapshot.

## Two-job and four-job comparison

The four-job restart used the same pinned source, target, compiler and
optimization settings. The GN arguments file kept its SHA-256, and the
existing `.ninja_log`, `.siso_deps` and `.siso_fs_state` were retained.
Three previously finished objects kept their timestamps and hashes. The
first 475 native outputs finished after the restart had no overlapping
paths with the 17,844 unique native outputs marked complete before it.
Siso starts a new invocation counter and recalculates the pending graph
when it resumes.

| Metric | Two jobs, 08:31:32–08:36:22 UTC | Four jobs, 08:38:33–08:43:24 UTC |
| --- | ---: | ---: |
| Sample duration | 290.2 s | 290.4 s |
| CPU utilization, mean across logical CPUs | 26.0% | 89.0% |
| All finished Siso actions per minute | 85.2 | 354.2 |
| Native CC/CXX actions per minute | 85.0 | 70.9 |
| Blink CC/CXX actions per minute | 46.9 | 47.5 |
| Peak RAM used | 4.02 GiB | 6.47 GiB |
| Minimum available RAM | 11.56 GiB | 9.10 GiB |
| Peak swap used | 0.5 MiB | 0.5 MiB |
| Peak CPU package temperature | 64 °C | 83 °C |
| Peak SSD temperature | 40 °C | 40 °C |
| Mean root-partition write throughput | 0.26 MiB/s | 1.95 MiB/s |
| SSD free at end of window | 368.30 GiB | 367.84 GiB |

The second window finished 1,365 Siso `ACTION` steps. The first window was
almost entirely native compilation. The change in work mix limits the
throughput comparison, and these samples do not establish a native build
speedup. SMART CRC stayed at 70, the ext4 and OOM counters stayed at zero,
and the post-restart kernel journal showed no new SATA, ext4, or OOM
events. Four jobs remained active after the observation window.

## Four-job and six-job native comparison

The source and GN argument checksum matched the preceding run. After a graceful
Siso interrupt, the six-job invocation reused the same build and dependency
state. Three sampled four-job objects still had identical timestamps and
hashes. In the first check, none of 393 newly completed native output paths
appeared among earlier completed paths.

| Metric | Four jobs, 09:03:45–09:08:35 UTC | Six jobs, 09:13:11–09:18:01 UTC |
| --- | ---: | ---: |
| Sample duration | 290.2 s | 290.3 s |
| Native CC/CXX actions per minute | 32.7 | 45.3 |
| Native actions, with Blink subset | 158 total, 135 Blink | 219 total, 219 Blink |
| CPU utilization, mean across logical CPUs | 50.8% | 76.0% |
| Peak RAM used | 6.28 GiB | 7.54 GiB |
| Minimum available RAM | 9.29 GiB | 8.03 GiB |
| Peak swap used | 0.5 MiB | 0.5 MiB |
| Peak CPU package temperature | 79 °C | 79 °C |
| Peak SSD temperature | 40 °C | 40 °C |

The six-job sample delivered about 39% more native actions per minute. These
were different sets of source files in a single incremental build, so the
observed rates leave whole-build speedup unknown. The initial six-job burst
reached 82 °C in the sampled telemetry before the native-heavy window.
Kurobuild exposes an 80 °C CPU cooling-control target and a 100 °C junction
limit. The thermal-throttle counters remained at zero. SMART CRC held at 70,
ext4 and OOM counts remained zero, and the kernel logged no new storage faults.
The build continued at six jobs. [Linux coretemp documentation](https://www.kernel.org/doc/html/latest/hwmon/coretemp.html)

## Baseline configuration

- Worker workspace outside Git, with separate pinned source and tools. The
  current run uses `~/kiwie-worker/chromium-159` on native ext4.
- Android ARM64 `chrome_public_apk` using `config/android-arm64.gn`, a local
  non-official build with debug symbols disabled. Initial setting is
  `KIWIE_JOBS=2`, passed explicitly to both gclient and autoninja. The
  successful baseline used incremental restarts at four and then six
  jobs. The name-only rebuild used `KIWIE_JOBS=6`.
- The stage runner logs elapsed time, CPU counters and load, available RAM,
  swap use and paging, available disk, disk I/O counters, temperatures and the
  kernel's OOM counter. It stops the stage and keeps outputs if a system OOM
  kill occurs, disk headroom drops below 35 GiB, or readable kernel logs
  report a SATA link or disk I/O error.
- Both APKs were built and verified. The baseline is installed on
  Teneichan. Kurobuild tailnet enrollment remains a separate setup item.

## Worker commands

Run from the KIWIE checkout or a deployed copy of its scripts and config.
`chromium-android.sh source` resumes a partial source checkout.

```sh
workspace="$HOME/kiwie-worker/chromium-159"
./scripts/chromium-android.sh source "$workspace"
./scripts/chromium-android.sh host-deps "$workspace"
./scripts/chromium-android.sh hooks "$workspace"
KIWIE_JOBS=2 ./scripts/chromium-android.sh build "$workspace"
./scripts/chromium-android.sh status "$workspace"
```

The host-deps command needs operator-authorized sudo. From the checkout, the
unprivileged build can run in a detached tmux session:

```sh
tmux new-session -d -s kiwie-build './scripts/chromium-android.sh build "$HOME/kiwie-worker/chromium-159"'
```

Keep `$workspace/logs`, `src/out/KiwieBaseline` and the primary
`source-bootstrap.log` for this initial run. Use the existing workspace for
incremental retries.

## Scrollable console view

On Kurobuild, the progress viewer can be attached from the console or SSH
while the build continues in its own tmux session:

```sh
"$HOME/kiwie-worker/recipe/scripts/show-progress.sh" "$HOME/kiwie-worker/chromium-159"
```

The upper pane samples Linux counters every three seconds. It displays host
CPU usage and package temperature, RAM and swap, SSD temperature and space,
disk I/O, physical network rates, load and uptime. Network totals include
all traffic on the sampled interfaces. A stage monitor started before this
feature lacks a start counter. In that case the display labels totals
`since display attached` and keeps the baseline across viewer restarts.
Each later guarded stage records the counters when it starts.

Dependency sync displays the latest dependency identified in the tool log and
the time since observed log, network or disk activity. Compilation uses task
counts emitted by Ninja or Siso. It displays a bar when the tool supplies a
total, and calculates rate and ETA after at least 45 seconds of observations.
The pipeline clock includes earlier checkout, sync and setup stages in the
same attempt. Estimated completion time reflects recent throughput.

Hardware alerts remain visible in the upper pane. The viewer classifies kernel
storage and OOM messages before the active pipeline as historical. New ATA
errors, link resets, filesystem errors, OOM kills and SMART CRC increases
remain latched for the pipeline. The viewer records events in
`logs/hardware-events.jsonl` and keeps its monitoring state in
`logs/dashboard-state.json`. Advisory thresholds are 85/95 °C for CPU,
60/70 °C for SSD, 25/75% swap usage, and 60/35 GiB free disk for
warning/critical. These dashboard thresholds do not control the build.
The build's existing disk, kernel-storage and OOM guards remain independent.

On Kurobuild the owner can enable SMART telemetry for the current boot once
with `sudo bash ~/kiwie-worker/recipe/scripts/start-smart-telemetry.sh`.
Its transient systemd timer reads `/dev/sda` roughly once per minute and
publishes only SSD temperature and CRC count to a root-owned file in `/run`.
The viewer needs no disk permissions. Missing or stale values appear
unavailable. There is no change to sudo permissions.

The lower pane follows the current stage log. Use PgUp or the mouse wheel
to browse, `q` to return to live, and `Ctrl+b` then `d` to detach. On the
physical monitor, Alt+F1 selects tty1 and Alt+F2 returns to the dashboard.
Only the dashboard pane needs restarting when updating its presentation.

### Power off from the dashboard

Press `Ctrl+b` then uppercase `S`, confirm with `y`, and authorize the
shutdown at Kurobuild's normal sudo prompt. The shutdown window sends a
single SIGINT to the verified Siso or Ninja coordinator and waits for the
workspace lock. Other guarded stages are allowed to finish. If the worker
still holds the lock after two minutes, the request is cancelled and
Kurobuild stays on. The record is in `logs/shutdown.log`.

## Graceful resource stops

The compile runner starts a separate resource guard. It samples every five
seconds and treats the following as stop conditions:

| Resource | Sustained for 30 seconds | On the next sample |
| --- | ---: | ---: |
| CPU package | At least 90 °C | At least 95 °C |
| Available RAM | At most 1.5 GiB | At most 768 MiB |
| SSD | — | At least 70 °C |

These are conservative operating choices for Kurobuild. The CPU reports a
100 °C junction limit. Available RAM uses Linux `MemAvailable`, which
accounts for reclaimable memory. Missing sensor readings leave that check
unavailable. A fast spike can occur between samples. The existing kernel,
disk and OOM guards remain active.
[Linux coretemp documentation](https://docs.kernel.org/hwmon/coretemp.html)

On a trip, the watcher sends one SIGINT to the verified Siso or Ninja build
coordinator. The build tool can save its incremental state as it exits.
The guard leaves the build stopped for review and never cleans the output
directory. The console shows the stop reason, which is also recorded in
`logs/resource-guard.log` and `logs/resource-guard.json`.

A guard can also attach to a compile that is already running, as it did for
the first six-job build:

```sh
python3 ~/kiwie-worker/recipe/scripts/monitor.py watch-resources ~/kiwie-worker/chromium-159
```

Only one watcher can attach per workspace. It needs no sudo access.

## Teneichan baseline QA

Overture's `teneadb` reached the ARM64 Pixel. Before installation,
`org.chromium.chrome` was absent. After installation it coexisted with
Google Chrome, Kiwi and Firefox. The first cold start reached Chromium's
first-run activity in 444 ms according to `adb am start -W`.

A dedicated localhost ADB forward targeted the baseline's process-specific
CDP socket. `/json/version` confirmed `Android-Package: org.chromium.chrome`,
`Chrome/159.0.8154.58` and protocol 1.3. The test used a separate tab and
closed it after the run. A synthetic render probe passed. In foreground
mode the public pages on `https://www.okoun.cz/` and
`https://kapybara.okoun.cz/` both returned HTTP 200 and rendered. An initial
navigation attempt timed out after the browser went into the background.
Account-authenticated flows and posting remain outside this baseline smoke
test. [Overture Android ADB workflow](https://github.com/hanenashi/overture/blob/main/teneichan_wireless_adb.md)

## First OPULE integration

The owner moved OPULE ahead of the Okoun modules while the Okoun and Kapybara
origins are in transition. Patch 0002 bundles the read-only OPULE viewer from
revision `e3787cd05f9c9d72c2f336bed6c1df5a4139e964` and lists how the
Chromium renderer gates the preview. [Patch notes](patches/README.md)

At 13:18 UTC, the first six-job incremental run generated GN files and
completed 242 Siso actions before the C++ compiler rejected
`blink::WebString::FromUTF8`. The pinned headers declare `FromUtf8`.
Corrected both calls and resumed at 13:20 UTC with the existing build outputs
and Siso metadata. The Chromium revision, GN arguments, toolchain and
`chrome_public_apk` target were the same as the label-only build.

A headless Chromium fixture loaded the JS in a CDP isolated world at a
phone-sized viewport. It verified the image and MP4 previews, navigation,
focus restoration and no media requests before interaction. The fixture
rejected a lookalike host, a non-default HTTPS port, other paths and a
same-origin subframe. Existing gallery links were present. The fixture and
build evidence are under `~/kiwie-evidence/kurobuild-2026-12-14/opule` on
Beechan.

The retry completed at 13:25:14 UTC. Siso reported 445 actions in 4 min
57 sec. The failed attempt and the successful retry spent 370 seconds in
the compile stage altogether. Peak sampled CPU and SSD temperatures were
81 °C and 40 °C. Minimum available RAM was 4.37 GiB and peak swap use
was 1.06 GiB. SMART CRC stayed at 70. The kernel journal showed no new SATA
link errors, filesystem errors or OOM kills during the two attempts. The
sampler exposes SSD temperature and CRC for this run.

The 517,042,599-byte APK reported Chromium 159.0.8154.58, label KIWIE and
ABI `arm64-v8a`. Verified both packaged OPULE resources byte for byte.
The APK uses package `org.chromium.chrome` and the same development signer
as the baseline. Its SHA-256 is
`a5e6c80ee02a8796955c14e26635812c0aa9da05538d9ff08c4513d6a19cdc28`.
The baseline, label-only and OPULE APKs occupy separate artifact paths on
Beechan. At 13:28 UTC, with owner approval, the signed OPULE APK updated
the baseline in place on Teneichan. The installed APK matched the build
digest, and Android launched its tabbed activity in 465 ms. The owner
then confirmed the preview worked and shared screenshots showing the
signed-in gallery and an opened image in the preview dialog.

## KIWIE launcher icon

The owner's transparent 1254 × 1254 PNG supplied the KIWIE launcher
artwork. Patch 0003 adds optimized color resources from mdpi through
xxxhdpi, a monochrome layer for themed launches, and references from both
manifest launcher drawables. The build started at 13:36 UTC with six jobs
in the retained output directory and the same Chromium revision, GN
arguments and APK target. [Icon patch](patches/0003-android-kiwie-launcher-icon.patch)

The first resource link failed after 38 seconds because AAPT2 requires
a resource reference for the adaptive background and the final APK's
resource filter omitted the monochrome PNG from its drawable bucket.
Moved the navy color into a named resource and the monochrome layer into
`mipmap-nodpi`. The retry started at 13:38 UTC in the same build tree.

That retry linked the resources and packaged an APK. After 802 actions,
Chrome's lint target reported three `UnusedResources` warnings for the
layers reached through the adaptive drawable XML. Added resource-specific
lint exceptions for the background, color foreground and monochrome
layer. Resumed the existing build to verify the final target with lint
enabled.

The final lint-only retry succeeded at 13:47:56 UTC, reusing the signed APK
from the preceding run. The packaged normal and round icons resolve to the
same three layers. The five color bitmaps and the themed bitmap match the
prepared artwork. The 517,100,811-byte ARM64 APK was copied to Beechan and
verified against the worker hash and the baseline signer. SHA-256 is
`fe4c8dbe6a4a6585d9658e00216d5660fed19fcd912e127807afef71f4aa1e44`.
Peak CPU and SSD samples were 81 °C and 40 °C. SMART CRC stayed at 70,
with no new SATA, filesystem or OOM events observed.

With owner approval, installed the icon build over the existing OPULE build
on Teneichan via Overture's `teneadb` and `adb install -r`. The update kept
the app data. The APK installed on the phone matched the verified SHA-256,
and Android reported a successful warm launch of Chromium's tabbed activity
in 323 ms.

## 2026-12-21 — Shared RTC investigation and next-session preparation

The owner confirmed that the Windows system/data drives had been disconnected
while the spare SSD ran Kurobuild Linux, then restored with the Linux disk
inactive. Windows event logs show an almost nine-hour forward clock correction
on 2026-12-14 at 23:33:16 Japan local time (14:33:16 UTC). Windows still uses a
local-time RTC convention; the earlier Linux RTC setting was not recorded.
A shared UTC/local RTC mismatch is the leading explanation, not a verified
Linux configuration reading.

A Windows time-server probe timed out until the owner allowed a time-related
firewall prompt on 2026-12-21; three subsequent probes worked with an approximately
3.33-second offset. No time-service resynchronization or clock-convention change
was performed. Added a preflight to `hardware.md` and the agent startup rules so
the next Beechan-controlled Kurobuild session checks both OS conventions and
coordinates preparation before builds resume. The planned preferred convention
is UTC for both systems, subject to the owner-assisted Windows/Linux steps and
round-trip verification. Existing disks and build outputs were not changed.
