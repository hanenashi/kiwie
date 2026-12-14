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

## 2. Compare the smallest playable module implementations

- Make a small KIWOUN read-only fixture. Reuse its CSS and a subset of its
  document-start scripts and settings. Test the exact origins
  `https://www.okoun.cz` and `https://okoun.cz`, including navigation away,
  redirects, subframes, lookalike domains, and same-document navigation.
- Prototype a built-in isolated-world loader with profile-scoped module
  storage. Prototype the equivalent using Chromium's Android extension core
  and a tightly scoped packaged extension. Use separate experimental build
  configurations and compare patch size, dependencies, binary impact, startup
  and negative security tests.
- Establish behavior for module load failure, new document, SPA navigation,
  reload and browser restart. Select the smallest approach that passes the
  security and lifecycle checks. [Pinned integration findings](archaeology.md)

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

- Add BOKOUN read navigation and durable drafts first. Continue same-origin
  authenticated traffic through the browser. Enable writes with a deliberate
  native submission UI and test ambiguous results without automatic retries.
- Add OPULE gallery and image selection, then explicit upload. Reuse Chromium
  Android's picker, media permissions and downloads. Test cross-site origin
  isolation and preserve OPULE's separate site session.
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
