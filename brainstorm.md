# KIWIE — Kiwi resurrection brainstorming

Created: 2026-12-08  
Status: planning / feasibility, no browser code or build infrastructure implemented yet.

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
| [Afterbird](https://github.com/danosito/afterbird) | Primary candidate for modern Android extension patches and build automation |
| [Canopy](https://github.com/Facilitat-dev/kiwi-browser) | Alternative Afterbird-derived candidate |
| [Cobalt](https://github.com/AurielSolaris/Cobalt) | Alternative browser revival and UI experiment |
| [Cromite](https://github.com/uazo/cromite) | Selective privacy and de-Googling references |
| [Ungoogled Chromium Android](https://github.com/ungoogled-software/ungoogled-chromium-android) | Reference for removing unwanted service dependencies |
| [Chromium Android build guide](https://chromium.googlesource.com/chromium/src/+/main/docs/android_build_instructions.md) | Authoritative build requirements and workflow |

Previous investigation found that the original archived Kiwi source identifies a Chromium 105 baseline, while the final APK's advertised version should not be treated as proof of its actual engine version. Verify source tags, actual engine versions, and licences before relying on any fork.

Afterbird appeared to have no newer published release after August 2026 when discussed; its current maintenance status, precise patch count, engine version and branch activity need rechecking. Do not depend on its maintainer for updates. Modern Chromium's desktop-Android extension infrastructure may make a smaller patch set possible; desktop support does not imply phone support out of the box.

Preferred strategy: current stable Chromium + a carefully audited modern Android extension patch set + selectively restored Kiwi usability. Compare candidates on the same engine baseline where possible. Rebuilding original Kiwi is optional archaeology, not a production target.

Record provenance, licences, commit SHAs, dependencies and findings. Do not blindly merge forks or copy branding. Preserve required notices and review third-party licensing before distribution.

## 3. Phase zero: Kurobuild, zero-investment local builder

Kurochan is an older Intel i7 Windows 11 desktop with 16 GB RAM and an RTX 3060. Exact CPU model, motherboard capabilities and storage health still need to be measured. GPU is not needed for Chromium compilation.

A spare 256 GB SSD is already physically installed with its cable disconnected. Use it for a completely independent, bootable Linux installation rather than modifying Windows or its existing WSL setup.

Owner-assisted physical setup:

1. Download and verify Ubuntu Server 24.04 LTS ISO from https://ubuntu.com/download/server and create an installation USB.
2. Shut down Kurochan, disconnect power, physically disconnect all Windows/data drives, and connect the spare SSD.
3. Connect wired Ethernet if available; boot installation USB.
4. Install minimal Ubuntu Server on the spare disk only; use ext4 and necessary boot partitions. Proposed hostname: kurobuild; user: hanenashi. Enable OpenSSH. No desktop environment or unnecessary packages. Disk encryption is a trade-off for unattended boot, not a mandatory setting; use appropriate physical security if unencrypted.
5. Verify the Linux disk boots independently. After setup, reconnect other drives with power off if desired; select OS through firmware boot menu. Never format or mount Windows/data drives for writes as part of this project.
6. Log in locally and obtain the LAN address with hostname -I. Verify the SSH host-key fingerprint locally, then arrange initial authenticated access from Beechan; authorize Beechan's public key, never copy private keys. Confirm key login before changing password authentication.
7. Beechan's Codex CLI can then handle remaining provisioning over SSH. Physical steps and owner approvals remain manual; ChatGPT can guide from installation-screen photos on Pixel.

Proposed post-install provisioning:

- Security updates, SSH, Tailscale, tmux, optionally Codex CLI on Kurobuild.
- Register kurobuild as a separate host in [Overture](https://github.com/hanenashi/overture). Kurochan and Kurobuild are the same physical machine and cannot run simultaneously.
- Avoid reusing Kurochan's Tailscale identity or SSH host keys.
- Configure persistent SSH, safe authentication and unattended build sessions.
- Disable automatic sleep during builds; verify cooling, temperatures, disk SMART health, memory and free storage.
- Start with approximately 16 GiB swap, resize only if justified by measurements. Restrict parallel compilation and linker concurrency to avoid OOM.
- Record actual CPU, RAM, filesystem and compiler versions. Keep secrets out of this public repository.
- Use native Linux filesystem, not a mounted NTFS source tree.

Provisional 256 GB budget: approximately 238 GiB before filesystem overhead. Example: 15 GiB OS/tools, 65 GiB source/dependencies, 95 GiB build outputs, 16–24 GiB swap, remaining capacity for working headroom. These are estimates, not measurements; actual source and outputs may exceed available storage. Check disk space after each phase, use shallow checkout where supported, avoid unnecessary targets, and stop safely if space becomes inadequate. No hardware purchases initially.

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

    codexon kurobuild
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

Only this brainstorm is being initialized now. Keep full Chromium checkout, output binaries and caches outside Git; publish artifacts separately when appropriate.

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
- [ ] Install Ubuntu Server on spare SSD and establish verified Beechan SSH access.
- [ ] Register Kurobuild in Overture; inventory hardware and resources.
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

Owner: prepare installation USB, disconnect existing drives, install Ubuntu Server on the spare SSD, enable OpenSSH and obtain its LAN address. Ask for assistance from Pixel as needed.

Beechan/Codex: after authenticated SSH and owner handoff, inventory Kurobuild and draft provisioning/build scripts. Do not begin expensive rentals, broad source changes or production release work yet.
