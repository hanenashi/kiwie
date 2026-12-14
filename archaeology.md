# Chromium Android build archaeology

Reviewed 2026-12-14.

## Baseline

Chromium 159.0.8154.58 was announced for Android stable on December 8. The
Chromium tag resolves to `dddaafb376caed960222ec039fe068737c3bb2db`. Use the
[release announcement](https://chromereleases.googleblog.com/2026/12/chrome-for-android-update_01806572868.html?hl=en_US)
and the [tagged build guide](https://chromium.googlesource.com/chromium/src/+/refs/tags/159.0.8154.58/docs/android_build_instructions.md).

Chromium calls for x86-64 Linux, 8 GB RAM minimum, more than 16 GB recommended,
and at least 100 GB free. The documented target `chrome_public_apk` creates
the standalone `ChromePublic.apk`. Separate bundle and Trichrome targets are
outside this test. The tagged Android BUILD file explicitly excludes secondary
ABI dependencies from the standalone APK. Host Linux utilities still build
where required. [Android build targets](https://chromium.googlesource.com/chromium/src/+/refs/tags/159.0.8154.58/chrome/android/BUILD.gn)

Use a pinned shallow checkout and sync Android dependencies with gclient.
Use the revision's SDK, NDK and Clang from the upstream hooks. The tagged
compiler configuration supports `symbol_level = 0`. Use a non-official release
configuration with remote execution disabled and two local jobs initially.
Use GN's `--fail-on-unused-args` so stale overrides fail at generation.
[Tagged compiler configuration](https://chromium.googlesource.com/chromium/src/+/refs/tags/159.0.8154.58/build/config/compiler/compiler.gni)

## Bare

Bare's published source recipe recommends at least 32 GB for its Docker VM and
reports repeated OOM kills with 16 GB. It estimates about 50 GB for the checkout
and hours to build. That data comes from an official, patched Desktop Android
build in an Ubuntu 22.04 container, with Rosetta on Apple Silicon. Use it to
plan for memory pressure on Kurobuild's native 16 GiB host. No comparable
measured peak memory is published in that recipe. Bare recorded a 6 h 15 min clean build in its own environment.
[Bare reproducibility notes](https://github.com/BareBrowser/bare-browser/blob/main/docs/reproducibility.md)

Bare uses ARM64 and symbol level zero for Chromium, Blink and V8. The baseline uses Chromium's
own defaults for subcomponent symbol flags.
[Bare source build guide](https://github.com/BareBrowser/bare-browser/blob/main/docs/build-from-source.md)

The Bare recipe requires a separate uBlock Origin asset. Packaging fails if it
is missing. The recipe also disables default Clang sample profiles for its
32-bit target because that checkout lacks the required AFDO data. Bare records
feature defaults being overridden by the field-trial test config. Each is
specific to the fork or target and gives no reason to change the baseline's
security, compiler, or feature defaults. The standalone APK target and external
checkout can be reused. [Bare build constraints](https://github.com/BareBrowser/bare-browser/blob/main/docs/build-constraints.md)

Bare's repository describes its initial matched 158.0.8127.42 snapshot, while
its 2.0.10 release is from November 30. Establish exact source and patch
provenance at a selected release before attempting a later reproduction.
[Bare build notes](https://github.com/BareBrowser/bare-browser/blob/main/BUILDING.md)
[Bare 2.0.10](https://github.com/BareBrowser/bare-browser/releases/tag/v2.0.10)

## Afterbird and Cromite

- Afterbird describes Chromium 151 and five patches atop Desktop Android for
  phone and extension behavior. Its latest GitHub release observed was v1.9.1,
  published August 20, 2026. The full build workflow on its default branch is
  present as a disabled definition. It is a later patch-reproduction reference.
  [Afterbird](https://github.com/danosito/afterbird)
  [Full build workflow](https://github.com/danosito/afterbird/blob/afterbird/.github/workflows/chromium_full_build.yml.disabled)
- Cromite documents a pinned Chromium base, ordered patch application, separate
  GN files and release-matched containers. The inspected base is 153.0.8010.37.
  Use its workflow as a provenance reference. Its Android settings include
  project-specific package, signing and product settings.
  [Cromite build guide](https://github.com/uazo/cromite/blob/master/docs/HOW_TO_BUILD.md)
  [Cromite GN configuration](https://github.com/uazo/cromite/blob/master/build/cromite.gn_args)

## Dedicated Okoun and Kapybara client

The label experiment uses Chromium as a browser engine for a small set of
site modules. Bare, Afterbird and Cromite remain references for patch
maintenance and Android behavior. KIWIE can measure the cost of Chromium's
extension core without adopting a general-purpose extension product.

### Existing modules and Android implementations

| Module and inspected revision | Existing browser contract | What to carry forward |
| --- | --- | --- |
| KIWOUN 0.2.30, `0d98e925` | MV3 content scripts and CSS at document start on the two classic Okoun HTTPS hostnames. The manifest requests `storage`, with no background service worker or asset exposure. Code uses asynchronous `chrome.storage.local` access and change notifications. | Reuse the ordered scripts and styles. Test settings, bookmarks and read position with a module-scoped adapter. The Android GeckoView wrapper already bundles the reader in a separate profile and supplies an app-private login UI. Use its session and navigation tests as references. [Manifest](https://github.com/hanenashi/kiwoun/blob/0d98e925e8d6fa1b933ecc476559fd32256be8ee/manifest.json) · [Android notes](https://github.com/hanenashi/kiwoun/blob/0d98e925e8d6fa1b933ecc476559fd32256be8ee/docs/android.md) |
| BOKOUN 0.12.2, `7d0a7b23` | Document-start userscript on `https://kapybara.okoun.cz`. Its grants are `GM_getValue`, `GM_setValue` and `GM_registerMenuCommand`; it also has a page-storage fallback. The reader uses Kapybara's authenticated same-origin transport and keeps settings, drafts and compact read markers. | Preserve the script and same-origin request budget. Supply private storage and a native enable control, then test history and SPA navigation. Keep auth in the site's browser context and preserve native posting and confirmation. [Userscript](https://github.com/hanenashi/bokoun/blob/7d0a7b23f8512575c9c394622baee6954ffdfcad/bokoun.user.js) · [Request and QA notes](https://github.com/hanenashi/bokoun/blob/7d0a7b23f8512575c9c394622baee6954ffdfcad/README.md) |
| BokounApp, `59b12354` | Native Android reader with an app-private WebView session, bounded local reader state and drafts. It uses `WebViewCompat.addWebMessageListener` with exact origin and main-frame checks, correlates requests, and uses the real site for confirmation. | Reuse its request IDs, cancellation, draft recovery and negative-origin tests as a design and QA reference. A Chromium renderer uses Mojo and document identity for its own transport. [Android transport](https://github.com/hanenashi/bokounapp/blob/59b123542da4cefad636124b48923f0fc3832738/app/src/main/java/com/hanenashi/bokounapp/transport/KapybaraWebViewTransport.kt) |
| OPULE 0.1.18, `e3787cd0` | MV3 `document_idle` script restricted to `https://opu.peklo.biz`, with `storage`, packaged crop editor and icon assets. Uses `chrome.runtime.getURL` for assets and switches to origin storage in a WebView. Android variants use GeckoView, System WebView, and a native gallery/uploader with its own OPU session. | Start with the read-only viewer adapted to the native OPU gallery. For preferences and the editor, evaluate app-private storage and a restricted asset resolver. Add file selection and explicit upload after testing framing, asset origins and session separation. [Manifest](https://github.com/hanenashi/OPULE/blob/e3787cd05f9c9d72c2f336bed6c1df5a4139e964/manifest.json) · [Android notes](https://github.com/hanenashi/OPULE/blob/e3787cd05f9c9d72c2f336bed6c1df5a4139e964/docs/android.md) |

### Chromium 159 integration points

All Chromium links in this section refer to the pinned baseline.

| Concern | Entry point and proposed experiment |
| --- | --- |
| Document-start work | `RenderFrameImpl::RunScriptsAtDocumentElementAvailable` calls the embedder's `RunScriptsAtDocumentStart`. The existing Chrome hook delegates to extensions when extension core is built. For a custom loader, evaluate finalized document identity, the top frame and the exact committed HTTPS origin at that boundary. Test redirects, same-document navigation, subframes and renderer replacement. Avoid a URL-only or main-world injection shortcut. [Content hook](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/content/renderer/render_frame_impl.cc#4266) · [Chrome renderer hook](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/renderer/chrome_content_renderer_client.cc#1511) |
| Script isolation and CSS | Chromium extension injection already calls `WebLocalFrame::RequestExecuteScript` with a defined world and `WebDocument::InsertStyleSheet`. A small loader can reuse these primitives, allocate stable isolated worlds, inject CSS as the document becomes available and test ordering against the first page script. Use a minimal test to prove the main world and cross-origin frames cannot call the module API. [Script injection implementation](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/extensions/renderer/script_injection.cc) · [Blink frame API](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/third_party/blink/public/web/web_local_frame.h) |
| Storage and native actions | Use a profile-keyed browser service with module ID and origin namespaces, bounded preferences and atomic draft writes. Grant only typed operations needed for the active document. Chromium's renderer/browser interface binders and `DocumentService` offer an ownership model keyed to a `RenderFrameHost`. Verify its committed origin in the browser process on every binding or operation, with document lifetime and request IDs. Keep cookies, raw filesystem operations, arbitrary URLs and evaluation out of the bridge. [Binders](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/chrome_browser_interface_binders.cc) · [Document service](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/content/public/browser/document_service.h) · [Committed origin API](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/content/public/browser/render_frame_host.h) |
| Bundled assets and updates | Use checked-in fallback asset bundles in the APK using an Android GN resource/asset target. Start with fixed known JS and CSS, plus a typed asset resolver for OPULE. Store verified downloaded bundles under app-private versioned directories. Associate an immutable selected version with each document and activate updates at the next navigation. [Android target definitions](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/android/BUILD.gn) |
| Extension reuse | The pinned GN file gates full extensions away from Android and enables extension core through desktop-Android support. A test build can exercise a tightly scoped packaged extension and reuse match rules, worlds and storage. Inspect `ComponentLoader` registration, privileged allowlists, storage support and Android lifecycle before choosing that route. Measure its graph, size, permission surface and UI overhead. [Extension build flags](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/extensions/buildflags/buildflags.gni) · [Component loader](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/extensions/component_loader.cc) |
| CDP and Overture | Chromium's Android `DevToolsServer` handles Unix sockets and connection authorization. The baseline already provided a process-specific socket and reported `org.chromium.chrome` to `/json/version`. For KIWIE, preserve authorization and add an explicit local development control if needed. Resolve the exact process socket, forward to Beechan loopback through authenticated ADB, and require the expected package on every new connection. Avoid a generic socket fallback when other browsers are active. [Android DevTools server](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/android/devtools_server.cc) · [Overture Wireless ADB](https://github.com/hanenashi/overture/blob/main/teneichan_wireless_adb.md) |
| Timer throttling and freezing | Blink's `PageSchedulerImpl` handles visibility and freezing policies, while `PageLifecycleStateManager` coordinates lifecycle state in content. Performance Manager freezing and Chrome's tab lifecycle code are related browser-side references. Confirm which policy actually runs on Android before any change. Start with foreground cancellation, rate limits and backoff. Measure hidden timer behavior only with CDP detached. [Blink scheduler](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/third_party/blink/renderer/platform/scheduler/main_thread/page_scheduler_impl.cc) · [Lifecycle state manager](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/content/browser/renderer_host/page_lifecycle_state_manager.cc) · [Freezing policy](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/components/performance_manager/freezing/freezing_policy.cc) · [Tab lifecycle](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/resource_coordinator/tab_lifecycle_unit.cc) |
| Screen-off and process death | Android's `TabPersistentStore` and `TabStateFileManager` are the tab restoration reference. Store module draft and reading position independently, then test restoration after discard and process death. Android Doze can defer network activity, and modern Android limits foreground-service starts. A foreground service or wake lock requires a justified, measured use case with clear user controls and battery budgets. [Android tab store](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/tabmodel/android/java/src/org/chromium/chrome/browser/tabmodel/TabPersistentStore.java) · [Android tab state files](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/tabpersistence/android/java/src/org/chromium/chrome/browser/tabpersistence/TabStateFileManager.java) · [Doze](https://developer.android.com/training/monitoring-device-state/doze-standby) · [Foreground service limits](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start) |
| Toolbars, gestures and files | Begin at Android's `TabbedRootUiCoordinator` and `ToolbarManager` for native controls. Review the tab compositor and Android Back handling before adding gestures. Reuse `ChromeContextMenuPopulator` and Android's `DownloadController` so link and file actions retain normal browser and Android controls. [Root UI](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/android/java/src/org/chromium/chrome/browser/tabbed_mode/TabbedRootUiCoordinator.java) · [Toolbar](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/android/java/src/org/chromium/chrome/browser/toolbar/ToolbarManager.java) · [Menus](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/android/java/src/org/chromium/chrome/browser/contextmenu/ChromeContextMenuPopulator.java) · [Downloads](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/browser/download/android/download_controller.cc) |

For a measured request to relax a specific timer, inspect
`FrameSchedulerImpl` queue policy and `WakeUpBudgetPool` before changing
the page-level scheduler. Keep any exception short, scoped to an explicit
operation on the active origin, and benchmark it with a hidden negative
control. Android in-app back gestures have a separate
`HistoryNavigationCoordinator`; preserve system Back behavior and gesture
cancellation. [Frame scheduler](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/third_party/blink/renderer/platform/scheduler/main_thread/frame_scheduler_impl.cc) · [Wake-up budget pool](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/third_party/blink/renderer/platform/scheduler/common/throttling/wake_up_budget_pool.cc) · [History navigation coordinator](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/android/java/src/org/chromium/chrome/browser/gesturenav/HistoryNavigationCoordinator.java)

Treat origin checks as two separate enforcement points: the document can
receive only its configured module, and the browser service validates a
module's actual caller and message type independently. Run isolation tests
against lookalike domains, redirect targets, opaque subframes and detached
frames. Keep browser partitioning and native Android file permissions intact.

The custom loader costs a new capability and storage implementation. The
extension option can reuse tested match rules and settings APIs, with a
larger Chromium build surface and Android integration cost. The first
prototype bundles OPULE's viewer and scoped CSS as Android-only GRIT
resources. In the pinned renderer's `RunScriptsAtDocumentIdle`, the Android
development configuration checks for the exact HTTPS OPU origin in the
outermost frame and skips prerendering. The script runs in a dedicated
isolated world and checks the OPU user panel URL before adding controls.
Gallery items use existing numeric IDs and same-origin `/p/` media URLs.
Media loads on preview, with no module storage or native messages needed.
Compare this against the extension option when testing asset resolution
for OPULE or userscript storage for BOKOUN. [OPULE patch](patches/0002-android-bundle-opule-gallery-preview.patch) · [Chrome content script API](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)

### Independent GitHub release channels

- **Engine.** Publish versioned APK assets with the dedicated Android package
  and signing key. Use the platform package installer and signing checks for
  engine updates. Keep Chromium security updates on a scheduled cadence and
  version the supported module API independently.
- **Modules.** Treat GitHub Releases as transport. Verify signatures over a
  deterministic signed representation with pinned trusted metadata keys.
  Manifest entries bind module ID, release channel, monotonic sequence,
  engine/API range, approved origin policy, expiry and archive size/hash.
  Plan key rotation and revocation before enabling automatic updates.
- **Activation.** Enforce a bounded archive and normalized file allowlist.
  Reject paths escaping staging, links, dynamic origin widening and unknown
  capabilities. Download and verify under app-private staging, use an atomic
  pointer to activate, and retain the last verified and bundled versions.
  Record accepted metadata sequence separately from the active module so
  local fallback does not permit a remote downgrade.
- **Operation.** Use explicit stable or experimental selection and a
  conservative update schedule. On failure retain a working verified module
  and surface the reason. Keep authenticated site requests out of the updater.
  Use development fixtures or locally sideloaded test bundles for rapid
  iteration. Production code accepts signed releases under the trust policy.

Chromium's `ComponentUpdateService` and `ComponentInstaller` are useful
references for registering versioned payloads, verifying files and handing
activation to the browser. Their existing protocol and trust configuration
are separate from a GitHub Releases channel. Compare reuse of the
installation lifecycle with the cost of changing its backend assumptions.
[Component update service](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/components/component_updater/component_updater_service.h) · [Component installer](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/components/component_updater/component_installer.h)

Evaluate an existing TUF implementation or its threat model before designing
bespoke metadata or key rotation. This pass defines tests and interfaces.
[The Update Framework specification](https://theupdateframework.github.io/specification/latest/)
