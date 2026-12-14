# KIWIE — Kiwi resurrection brainstorming

Created: 2026-12-08  
Status: baseline build feasibility. Kurobuild is provisioned and the pinned source is checked out. Android dependency sync resumed after a replacement SATA cable passed a verified read/write check. See [buildlog.md](buildlog.md) for the current experiment state.

## 1. The idea

Kiwi Browser is discontinued, but its source and several independent revival efforts survive. KIWIE is a proposed independent Android browser inspired by Kiwi: a modern Chromium engine, desktop-style extensions on phones, a lean interface, and a sustainable security-update workflow.

Do not simply rebrand an old Kiwi APK or maintain an ancient Chromium engine. The goal is to reproduce the useful experience while minimizing the maintenance delta from current upstream Chromium.

Priorities:

- Desktop extensions on Android, particularly locally developed extensions.
- A complete, modern web engine and intact security mechanisms.
- Lightweight, phone-friendly UI, optionally with bottom address bar and one-handed navigation.
- No mandatory account, unwanted newsfeed, promotional clutter or bundled AI assistant.
- Local bookmarks, passwords, downloads and settings; consider export/import and optional sync later.
- Independent package name, signing keys and branding; install alongside original Kiwi.
- Repeatable builds and timely security updates, rather than feature accumulation.

## 2. Archaeology and upstream candidates

| Project | Role |
| --- | --- |
| [Kiwi source](https://github.com/kiwibrowser/src.next) | Original UI, extension behavior and build history |
| [Kiwi releases](https://github.com/kiwibrowser/src.next/releases) | Historical APKs for comparison |
| [Kiwi extension patches](https://github.com/kiwibrowser/chromium_extension_patches) | Historical extension implementation |
| [kiwibrowsercn repositories](https://github.com/orgs/kiwibrowsercn/repositories) | Additional preserved source and build references |
| [Chinese Docker recipe](https://github.com/kiwibrowsercn/docker_image) | Historical build environment, not assumed to work today |
| [Bare](https://github.com/BareBrowser/bare-browser) | Modern Android build and resource constraints, plus extension and browser behavior references |
| [Afterbird](https://github.com/danosito/afterbird) | Primary candidate for modern Android extension patches and build automation |
| [Canopy](https://github.com/Facilitat-dev/kiwi-browser) | Alternative Afterbird-derived candidate |
| [Cobalt](https://github.com/AurielSolaris/Cobalt) | Alternative browser revival and UI experiment |
| [Cromite](https://github.com/uazo/cromite) | Selective privacy and de-Googling references |
| [Ungoogled Chromium Android](https://github.com/ungoogled-software/ungoogled-chromium-android) | Reference for removing unwanted service dependencies |
| [Chromium Android build guide](https://chromium.googlesource.com/chromium/src/+/main/docs/android_build_instructions.md) | Authoritative build requirements and workflow |

Previous investigation found that the original archived Kiwi source identifies a Chromium 105 baseline, while the final APK's advertised version should not be treated as proof of its actual engine version. Verify source tags, actual engine versions, and licences before relying on any fork.

See [archaeology.md](archaeology.md) for the current review of Bare, Afterbird, and Cromite. Desktop Android support does not imply phone support out of the box.

Preferred strategy: current stable Chromium + a carefully audited modern Android extension patch set + selectively restored Kiwi usability. Compare candidates on the same engine baseline where possible. Rebuilding original Kiwi is optional archaeology, not a production target.

Record provenance, licences, commit SHAs, dependencies and findings. Do not blindly merge forks or copy branding. Preserve required notices and review third-party licensing before distribution.

## 3. Phase zero: Kurobuild, zero-investment local builder

Kurobuild runs Ubuntu Server 24.04 LTS on the spare 512 GB SATA SSD in Kurochan.
The Windows and data drives were physically disconnected during installation.
The worker has an Intel Core i7-6700K with four cores and eight threads, 16 GiB
of DDR4, and an Intel AX210-series Wi-Fi adapter. The RTX 3060 is idle during
compilation. See [hardware.md](hardware.md) for measured capacity and SMART data.

Initial root capacity is about 468 GiB from ext4 and 437 GiB was available before
provisioning. Approximately 20 GiB of active swap is configured. Beechan owns
the orchestration, SSH access, build monitoring, and eventual Pixel QA.
Kurobuild has its own SSH host key and awaits Tailscale enrollment under a
separate identity. Only one OS runs on the machine at a time.

Use native ext4 for the shallow checkout and output. Check actual disk usage
and SMART data before increasing the workload. Initial parallelism is two
local jobs. The build runner records resource samples and stops if it observes
an OOM kill, less than 35 GiB free, or a storage I/O fault in the kernel journal.

## 4. Build feasibility first

Do not start changing browser features until a clean baseline build works.

- Install the official Chromium Android toolchain using depot_tools, gclient and upstream dependency scripts. Use the pinned SDK/NDK/Clang and current supported GN/Siso/Ninja workflow, not arbitrary system compiler versions.
- Choose and record an actual supported stable Chromium revision and matching dependencies. Use a shallow checkout if supported, with Android as target OS.
- Build one standalone ARM64 Android APK, no desktop builds, no unnecessary test binaries or debug symbol payload. Use an optimized build with symbol levels and job limits appropriate to the selected revision. Verify options against upstream rather than guessing GN flags.
- Install a reference APK on Teneichan (Pixel) using ADB. Ensure its application ID does not collide with installed browsers.
- Record clean and incremental build times, peak RAM/swap, disk footprint, temperatures, APK size and any failures.
- Preserve logs and exact commands; keep source/build trees outside the KIWIE Git repository.
- Audit and reproduce an existing modern extension-enabled build (Afterbird or better candidate), then apply the minimal patch set to our chosen Chromium version.
- Test locally installed extensions, then attempt a real upstream version/security upgrade before investing in UI customization.

The initial clean build may take many hours on the old i7. Speed and space remain unknown until measured. No assumption of success.

## 5. Architecture: interchangeable local and rented builders

Control topology:

    Teneichan (Pixel / Termux)
        -> Beechan (permanent orchestration, Overture, Codex)
            -> Kurobuild (local bare-metal Linux)
            -> Cloudbuild (temporary rented x86-64 Linux)
        <- APKs, checksums, logs and benchmark reports

Beechan should coordinate rather than perform the heavy compile. Overture already provides persistent tmux/Codex sessions and remote Android testing through authenticated wireless ADB. Reuse these established mechanisms where practical.

Keep provisioning and builds portable between local and cloud hosts. Initially use simple native scripts, not Docker; consider containers only if they demonstrably improve reproducibility.

Possible future interfaces (not implemented):

    devto kurobuild
    kiwibuild local
    kiwibuild cloud
    kiwibuild status
    kiwibuild destroy

Cloud builder targets: x86-64, 16–32 vCPU, 64–128 GB RAM, 500 GB–1 TB SSD, Ubuntu, no GPU. Android ARM64 is cross-compiled.

Candidates:
- [Hetzner Cloud](https://www.hetzner.com/cloud/): dedicated-vCPU CCX plans, hourly billing. First comparison candidate; ensure disk capacity including volumes.
- [Google Cloud Spot](https://cloud.google.com/spot-vms/pricing): inexpensive preemptible compute, possible interruption; persist critical state separately.
- [Scaleway](https://www.scaleway.com/en/pricing/virtual-instances/): alternative hourly compute.
- [Sakura Cloud](https://cloud.sakura.ad.jp/): domestic Japan option, Ishikari region; likely more expensive.
- [GitHub larger runners](https://docs.github.com/en/actions/reference/runners/larger-runners): possible CI approach; check plan eligibility, limits and runtime charges.
- [Hetzner dedicated / auction](https://www.hetzner.com/sb/) and [Cherry Servers](https://www.cherryservers.com/): dedicated hardware if sustained build workload eventually warrants it.

Previous discussion used rough estimates of around JPY 500–2,000 for occasional lower-cost cloud builds, not verified all-in quotes or guaranteed build durations. Recheck live region prices, VAT/tax, storage, snapshots, egress and actual runtime before renting. Do not provision paid resources without explicit owner approval and a cost cap.

Suggested cloud lifecycle: approve budget -> provision -> authenticated SSH -> verify/pin source -> apply patches -> compile/test -> retrieve artifacts and logs -> verify retrieval -> destroy only project-owned resources. Shutting down a VM may not stop billing. Add a maximum lifetime, failure cleanup, and residual-volume/snapshot checks. Never delete unrelated instances. Compare cold and incremental costs; investigate persistent build caches versus their storage and transfer costs. Do not put release signing keys on ephemeral hosts; sign on a trusted machine.

## 6. Sensible slimming

Principle: keep a full modern web engine, slim down browser-level extras. Prefer existing runtime switches and supported build-time options to invasive source deletion. A hidden feature is not necessarily absent from the binary.

Candidates for removal/disablement, subject to dependency audit and tests:
- Google account/cloud sync, Discover, promotional UI, shopping/price tracking.
- Unwanted telemetry, background connections and speculative prefetch.
- Bundled AI features/models, Lens, optional translation and casting integrations.
- Optional enterprise/VR/AR/printing features if independent of required capabilities.

Preserve local password management, PDF support, downloads, bookmarks, accessibility, IME, web permissions and useful developer tooling. Preserve Blink, V8/WASM, Skia/GPU, networking/TLS, cookies/storage, service workers, media playback/codecs, WebRTC, sandbox, site isolation and certificate validation. Investigate Safe Browsing/privacy trade-offs without silently weakening protection. Never remove security features for convenience or size.

Measure each change rather than claiming dramatic savings. Maintain Chrome extension API compatibility (MV2/MV3 where feasible), package installation, popups, permissions, background behavior, content scripts, network interception and clipboard/file handling. MV2 support may become increasingly expensive as upstream evolves; assess feasibility per version.

## 7. Test laboratory

- [KIWOUN](https://github.com/hanenashi/kiwoun): content scripts, CSS injection, storage, sessions, navigation and extension lifecycle.
- [OPULE](https://github.com/hanenashi/opule): image uploads, file picker, clipboard, popups and integration.
- uBlock Origin (MV2) and uBlock Origin Lite (MV3): blocking APIs and permissions.
- Okoun.cz: real-world login/session behavior (test accounts or owner-approved existing sessions, no profile extraction or automated posting).
- YouTube: video, fullscreen and media controls.
- Japanese websites: fonts, IME, text rendering and general compatibility.
- Original Kiwi screenshots and behavior for comparison; historical APKs only in controlled testing, not sensitive everyday browsing.

Use Overture's Android QA helpers, CDP and ADB, adapting package/socket checks to KIWIE. Test install/update/uninstall, crash recovery, state persistence, background/foreground transitions and extension permission prompts. Verify browser identity before controlling it.

Benchmarks: APK/installed size, cold startup, idle and active RAM, unsolicited network connections, clean/incremental build duration, peak storage/memory, patch count, extension compatibility and upgrade regression count.

## 8. Proposed repository layout and engineering rules

    kiwie/
      brainstorm.md
      README.md
      AGENTS.md
      CHROMIUM_VERSION
      archaeology/
      patches/
      config/
      scripts/
      branding/
      tests/
      docs/
      benchmarks/

Build scripts, the baseline config, and measured setup notes are now tracked. Keep the complete Chromium checkout, output binaries and caches outside Git.

- Pin upstream revision, dependency/tool versions and third-party patches; document provenance and licences.
- Store modifications as small ordered patches, each with purpose, rationale, upstream reference and tests. Retire patches when upstream supersedes them.
- Keep experimental/stable builds separate. Do not claim a build is secure or production-ready merely because it compiles.
- Monitor upstream stable security releases and prioritize rapid updates; do not distribute stale builds as safe everyday browsers.
- Never bypass sandbox, TLS validation or other security protections to get a build working.
- No credentials, private keys, browser profiles, tokens, personal network addresses or signing secrets in Git or logs.
- Obtain approval for spending, destructive operations or live infrastructure changes. This document is planning, not authorization.
- Establish independently controlled application ID and signing strategy before public release; preserve signing keys securely for future upgrades.
- Record exact commands, benchmark evidence and unresolved failures. Aim for repeatable builds; do not claim bit-for-bit reproducibility until tested.

## 9. Roadmap and decision gates

### Phase 0 — preparation
- [x] Create KIWIE repository and capture brainstorming.
- [x] Install Ubuntu Server on spare SSD and establish verified Beechan SSH access.
- [x] Add the Kurobuild workflow in Overture and inventory hardware and resources.
- [ ] Audit candidate repos and licensing; capture original Kiwi reference material.

### Phase 1 — prove the build
- [ ] Build clean upstream Chromium ARM64 APK and install on Pixel.
- [ ] Record local performance and resource usage.
- [ ] Reproduce modern extension-enabled build.
- [ ] Validate KIWOUN, OPULE and blockers.
- [ ] Complete at least one upstream Chromium version/security upgrade.

### Phase 2 — cloud experiment
- [ ] Make the same build scripts portable to a clean rental host.
- [ ] Obtain owner approval for one capped rental; compare identical build revision/configuration with local results.
- [ ] Verify artifact retrieval, cleanup and actual cost; decide if local hardware upgrades are justified.

### Phase 3 — actual browser development
- [ ] Establish independent package identity and branding.
- [ ] Restore useful Kiwi UX in small increments.
- [ ] Disable unwanted services one at a time with regression testing.
- [ ] Establish release signing, security update tracking, automated smoke tests and rollback process.

Success is not merely compiling an APK once. Success is being able to maintain a useful Android browser with regular upstream engine updates at a sustainable cost.

## 10. Immediate next action

Monitor the resumed pinned ARM64 experiment using the original checkout and
logs. Keep the storage guard active while measuring longer workloads.
The CPU has four physical cores and 16 GiB RAM. Bare reports OOM kills at that
RAM size in its Docker environment, so treat this attempt as a measured
experiment. Stay within the existing hardware and avoid paid resources.
