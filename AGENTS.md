# KIWIE working rules

For Okoun integration, start in [Okoun Gateway](https://github.com/hanenashi/okoun-gateway)
and read `docs/okounguts.md` and `START_HERE_FOR_CODEX.md`. Gateway owns both
DOM dictionaries. Kiwoun uses `OkoungutsClassic` on `prastary.okoun.cz`.
Use the Gateway asset at build time if Kiwie bundles it. Keep Kiwie's
browser code and its packaging separate from selector maintenance in Gateway.

- Beechan controls the experiment. Run fetches and builds as a regular user on
  Kurobuild or an explicitly approved worker.
- Read `buildlog.md` and `hardware.md` before resuming. Check logs, disk and RAM
  before restarting a stage. Continue the same output directory after a normal
  failure. Preserve uncommitted changes and inspect a dirty source checkout.
- Keep browser sources, outputs, metrics, full logs and APKs outside this
  repository. Commit reproducible scripts, safe summaries and exact revisions.
- The first baseline is unmodified upstream Chromium. Retain Chromium security
  features. Validate proposed GN arguments against the pinned source.
- Use Tailscale and verified OpenSSH host keys. Keep credentials, private
  addresses, signing keys, device serials and browser data out of commits and
  copied logs. Request owner interaction for sudo or device enrollment as
  needed. Keep sudo password-protected.
- The Windows and Linux installations share hardware and the motherboard RTC.
  Before the next Kurobuild boot or build resumption, follow the shared-clock
  preflight in `hardware.md`; the December 2026 OS swap left Windows almost nine
  hours behind until synchronization corrected it. Check both OS clock conventions
  and agree on one before making changes. Keep the worker's writes on its Linux
  SSD. No hardware purchases, paid services or public releases without owner
  authorization.
- Check an APK's application ID, signing and ABI before installing it. Preserve
  the Pixel's installed browsers and their data.
