# KIWIE | A programmable Okoun and Kapybara client

KIWIE is a dedicated Android client for classic Okoun and Kapybara built on
an independently compiled Chromium engine. It should make those sites
pleasant to use on a phone and give the owner a short development loop for
site-specific JavaScript and CSS. Browser-wide extension compatibility,
extension stores, and Play distribution are outside the initial scope.

The current development build runs on Teneichan with the KIWIE label, the
custom adaptive launcher icon and the built-in OPULE preview. Kurobuild
compiled a clean Chromium 159.0.8154.58 ARM64 baseline and reused its build
tree, toolchain, GN configuration and APK target for all three patches.
[Build log](buildlog.md) · [Patch notes](patches/README.md)

## Site modules

| Module | Product role | Source |
| --- | --- | --- |
| KIWOUN | Classic Okoun reader, bookmarks and touch-friendly controls | [KIWOUN](https://github.com/hanenashi/kiwoun) |
| BOKOUN | Kapybara reading, navigation and deliberate composition | [BOKOUN](https://github.com/hanenashi/bokoun) |
| OPULE | Image management, gallery and explicit uploads | [OPULE](https://github.com/hanenashi/OPULE) |

Reuse existing scripts, styles and proven interaction code. Define narrow
module APIs from actual dependencies. Keep account sessions in Chromium's
profile and preserve native navigation and the site's own submission and
confirmation flow. Give each module its own persistent preferences and drafts
storage. Page-accessible storage can continue to serve the site itself.

The first built-in module is OPULE's read-only gallery preview on
`https://opu.peklo.biz/?page=userpanel`. It reuses the existing viewer for
images and MP4s, opening media when requested. The owner verified the image
preview in the signed-in gallery on Teneichan. Image selection and explicit
upload are next.

The owner reports that the recent Kapybara site is expected to move from
`kapybara.cz` to `okoin.cz` and that classic `okoun.cz` will move to a
destination still to be announced. Keep KIWOUN's priority provisional and
confirm the live origins before implementing or migrating either Okoun
module. The domain change does not block OPULE.
[Chromium 159 integration notes](archaeology.md)

## Release model

Ship the engine APK through GitHub Releases under a dedicated Android package
and signing identity once the experiment moves past development builds. Pin
Chromium revisions and plan regular upstream security releases.

Module packages have independent versions and working bundled fallbacks. The
production client should verify signed release metadata, package hashes and
compatibility before activation. Keep stable and experimental channels
explicit and independently versioned. Activate packages atomically and keep
the last verified version for local recovery. Day-to-day development should
be a module publish and page reload. [Implementation roadmap](roadmap.md)

## Lifecycle and safety

Preserve Chromium's sandbox, origin isolation and TLS validation. Bind
injection and any native messages to the intended top-level document and
origin. Use authenticated site traffic conservatively and respect the
existing server session and posting rules.

Treat screen-off correctness as the ability to recover position, unsent
drafts and account state on return. Measure Android and Chromium lifecycle
behavior before considering any scoped exemption or foreground service.

Beechan owns verified APKs, evidence and Overture QA. Kurobuild owns the
Chromium workspace and incremental outputs. Teneichan runs explicitly
approved Android checks. Keep project logs, APKs, signing keys and private
device data out of Git.
