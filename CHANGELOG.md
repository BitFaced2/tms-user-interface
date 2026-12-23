# Changelog

## 0.1.7 — Reliable interface file loading

- Serve the interface with explicit HTML, JavaScript, CSS, and image content types instead of relying on Windows registry mappings. Incorrect mappings could cause Edge to block styles and scripts, leaving a broken layout and unresponsive buttons.
- Preserve browser security headers, automation logic, playback timing, settings, and the original scripts.
- Add a regression check for incorrect OS mappings, exercise the browser suite with those mappings, and verify content types in the packaged executable.
- Reproduced and resolved the failure in local Microsoft Edge with simulated incorrect mappings. The station's actual cause and its Windows 10 installation still need confirmation.

## 0.1.6 — PlayoutONE request compatibility

- Restore the supplied sender's HTTP command encoding: spaces in `GET CURRENT PLAYER POSITION_MS` are sent as `%20`, rather than form-style `+` characters.
- Require simulated PlayoutONE endpoints to validate the command, and add an integration check for the exact original request encoding.
- Keep playback detection, timing, connection settings, and output switching behavior unchanged. This fixes a compatibility difference found while investigating a studio report; the report's root cause still requires confirmation from that installation.

## 0.1.5 — Updated sender timing and public repository

- Apply the revised sender defaults: 0.5-second polling, three frozen-position checks, immediate playing confirmation, and eight-second idle confirmation.
- Add separate ads/studio delay controls and migrate older settings with exact backups and preservation of custom values.
- Restore the missing end of the supplied updated receiver's `serve_forever()` call; the app's receiver already had a complete startup path.
- Keep connection-loss handling, ad-finish rules, authentication, and manual-override behavior intact.
- Redact the deployment address from public reference scripts and Git history, retaining exact originals and old artifacts privately.
- Record the supplied diff and review; expand coverage to 65 Python and 13 browser checks.

## 0.1.4 — Themes and custom application icon

- Add a top-right light/dark toggle with a system-based default and a remembered browser preference.
- Style every operator screen, form, warning, and confirmation dialog for dark mode while retaining the compact layout.
- Add a custom TMS-colored broadcast monitor icon; explicitly assign it to desktop and Start menu shortcuts as well as using it in the executable, installer, and browser tab.
- Add browser checks for theme persistence and unavailable browser storage; preserve existing automation behavior.

## 0.1.3 — Compact overview

- Remove the top-right PlayoutONE/vMix role badge and the overview's introductory tagline and description.
- Reduce header height, card padding, and vertical gaps so the overview fits shorter desktop windows.
- Retain scrolling when expanded settings, warnings, long activity lists, or smaller windows need it.
- Preserve automation behavior and saved settings.

## 0.1.2 — Simplified operator interface

- Remove all operator test-mode controls, indicators, messages, and runtime simulation behavior. Start automation now always runs normal operation; the app still starts stopped.
- Migrate existing settings automatically, preserving addresses, keys, input numbers, timing, and an exact backup of the previous file.
- Reject legacy simulated sender messages without switching output.
- Replace bundled development documentation with a concise operator guide and clean up the old documents during installer upgrades.
- Keep automated tests in the repository: 56 Python checks, 10 browser checks, and packaged startup/upgrade checks.
- Preserve original scripts, normal switching rules, and connection-loss handling.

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
