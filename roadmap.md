# KIWIE roadmap

## 1. Verify the independent engine

- Preserve the Chromium 159 baseline APK, its signer and digest, the working
  build tree, and resource telemetry. Install on Teneichan with owner approval.
- Test startup, a rendering fixture and public Okoun/Kapybara navigation.
  Verify package identity before opening any CDP session.
- Build and verify the label-only KIWIE APK. Measure completed actions and
  elapsed time in the existing workspace.
- Before distributing KIWIE, choose an independent Android application ID
  and owner-controlled release key. Validate side-by-side install, clean
  profile, same-signer upgrade and on-device rollback expectations. Keep the
  development APKs and release signing workflows distinct.

## 2. Ship a built-in OPULE gallery preview

- The bundled OPULE viewer passed the browser fixture for image and MP4
  selection, focus restoration, origin and path gating, and user-triggered
  media requests. The signed-in image preview also worked on Teneichan.
- Check reload behavior and MP4 playback on Android. Compare the
  isolated-world implementation against a tightly scoped Android
  extension core prototype when independently updatable modules or
  profile-scoped storage require a choice. Compare the permission model,
  patch size, dependencies and binary impact.
- Add OPULE image selection and explicit upload with Chromium's Android
  picker, media permissions and downloads. Preserve the site's session and
  confirmation flow. [Pinned integration findings](archaeology.md)

## 3. Add module releases independently of Chromium

- Package deterministic archives per module with explicit resources,
  versions, allowed origins, and engine/API compatibility. Start with bundled
  fallbacks. Validate packaging against BOKOUN's userscript storage contract
  and OPULE's assets and file flows.
- Prototype an offline verifier with trusted public keys and signed
  stable/experimental metadata. Test expired, replayed, wrong-channel,
  wrong-module, oversized, hash-mismatched and path-traversal packages.
- Stage and verify an archive privately before switching an atomic active
  version pointer. Retain a previously verified version and the bundled
  fallback. Distinguish a local rollback from accepting older remote
  metadata and test storage-schema compatibility.
- Publish versioned artifacts on GitHub Releases. Keep signing credentials
  outside repositories and separate module signing from Android signing.
  Ship one module update end to end without rebuilding Chromium.

## 4. Expand the site workflows

- Confirm the Kapybara and classic Okoun destinations after their announced
  migration. Prioritize BOKOUN read navigation and durable drafts once its
  origin is confirmed. Reassess KIWOUN against the confirmed classic site
  and decide whether to port it. Keep each origin separately scoped.
- Continue same-origin authenticated traffic through the browser. Enable
  writes with a deliberate native submission UI and test ambiguous results
  without automatic retries.
- Add native toolbar actions and gestures once the module boundary is stable.
  Keep browser back navigation, accessibility and predictable external links.

## 5. Measure suspend/resume and maintain releases

- Compare real Android foreground, background, screen-off, Doze and
  process-death paths without an attached DevTools session. Measure requests,
  battery behavior and restoration of tab, scroll anchor and unsent draft.
- Start with foreground-only reads, cancellation, backoff and restore on
  return. Evaluate scoped lifecycle exceptions only for a measured use case.
- Preserve Chromium security mechanisms. Run the smoke tests against a real
  upstream security update and exercise the engine update and independent
  module update paths before treating the client as maintainable.
