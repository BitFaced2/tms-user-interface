# Changelog

## 0.1.1 — TMS branding and simulated broadcast testing

- Use the existing Total Media Sports logo and square icon in the interface, browser tab, executable, and installer.
- Apply the TMS red, blue, and charcoal palette while retaining green health and amber warning indicators.
- Add a local broadcast simulator for browser tests, using isolated temporary settings and loopback-only endpoints.
- Expand automated coverage to 53 Python checks and 10 browser checks, including 25 repeated complete ad breaks, source/vMix failures, recovery, and separate sender/receiver behavior.
- Refresh the documentation screenshot and record asset provenance and simulation coverage.
- Preserve existing switching behavior and both original scripts unchanged.

## 0.1.0 — Initial Windows preview

- Preserve both supplied scripts unchanged.
- Add the local broadcaster interface, saved settings, background start/stop controls, connection monitoring, verified output, and rotating activity logs.
- Preserve original playback confirmation and ad-finish rules.
- Apply the agreed connection-loss policy: keep output, cancel pending actions, notify in the interface, and resume using fresh information.
- Add a shared connection key and explicit matching test/live modes.
- Add Windows portable/installer packaging and an in-app update implementation. Production update publishing and signing remain unconfigured.
- Add automated regression, fake-device HTTP integration, API, and browser checks.

See [ADDED_FEATURES.md](ADDED_FEATURES.md) for the complete list of behavior changes and limitations.
