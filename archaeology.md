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
