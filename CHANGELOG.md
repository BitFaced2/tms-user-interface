# Changelog

## 0.1.0 — Initial Windows preview

- Preserve both supplied scripts unchanged.
- Add the local broadcaster interface, saved settings, background start/stop controls, connection monitoring, verified output, and rotating activity logs.
- Preserve original playback confirmation and ad-finish rules.
- Apply the agreed connection-loss policy: keep output, cancel pending actions, notify in the interface, and resume using fresh information.
- Add a shared connection key and explicit matching test/live modes.
- Add Windows portable/installer packaging and an in-app update implementation. Production update publishing and signing remain unconfigured.
- Add automated regression, fake-device HTTP integration, API, and browser checks.

See [ADDED_FEATURES.md](ADDED_FEATURES.md) for the complete list of behavior changes and limitations.
