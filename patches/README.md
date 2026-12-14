# KIWIE Chromium patches

Apply in numerical order to the pinned Chromium revision
`dddaafb376caed960222ec039fe068737c3bb2db` (Android stable 159.0.8154.58).
The patches are independent of Bare, Afterbird and Kiwi.

| Patch | Scope | Verification |
| --- | --- | --- |
| [0001](0001-android-display-name-kiwie.patch) | Set the non-translatable Chromium Android `app_name` resource to KIWIE. The application manifest resolves its label from that resource. | Compare baseline and rebuilt APK package identity, version, signer, native ABIs and Android label using the pinned SDK tools. Record incremental work in [buildlog.md](../buildlog.md). |
| [0002](0002-android-bundle-opule-gallery-preview.patch) | Bundle an isolated-world image and MP4 viewer on the top-level OPU user panel at document idle. | Exercise gallery navigation, user-triggered media loading, and rejection of off-origin links, frames and pages. |

Patch 0002 reuses the viewer from
[OPULE 0.1.18](https://github.com/hanenashi/OPULE/blob/e3787cd05f9c9d72c2f336bed6c1df5a4139e964/src/viewer.js)
and adapts it to the native OPU gallery with scoped CSS.

The resource came from Chromium's
[`res_chromium_base/values/channel_constants.xml`](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/chrome/android/java/res_chromium_base/values/channel_constants.xml).
This initial experiment keeps package `org.chromium.chrome` and Chromium's
development signer. Keep the baseline and label APK as separate artifacts on
Beechan. A dedicated application ID and release key are a later milestone.

Use the existing verified baseline output directory:

```sh
KIWIE_JOBS=6 ./scripts/chromium-android.sh build-kiwie-label "$HOME/kiwie-worker/chromium-159"
# Save the label-only APK before adding OPULE.
KIWIE_JOBS=6 ./scripts/chromium-android.sh build-kiwie-opule "$HOME/kiwie-worker/chromium-159"
```

The entry point requires the pinned source and precisely the tracked patch
diff. The artifact path is shared with the baseline build, so verify and
preserve the baseline APK before starting this experiment.
