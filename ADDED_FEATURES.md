# Additions to the supplied scripts

This ledger separates preserved automation from additions and intentional changes. The baseline is `originals/ad_auto_client.txt` and `originals/ad_auto_server.txt`; neither is edited.

## Added in 0.1.1

- Existing Total Media Sports logo and square icon applied to the interface, browser tab, Windows executable, and installer. The theme uses TMS red, blue, and charcoal; status colors keep their operational meanings.
- Local broadcast simulator and expanded automated coverage: complete breaks, pending-return cancellation, timeouts, recovery, separate sender/receiver instances, and continued background operation after closing the browser.
- Test-only simulator endpoints are not included in the packaged app or production API.

The automation logic is unchanged in this release. The source logo/icon and original scripts are preserved unchanged. See [branding provenance](docs/BRANDING.md) and [test coverage](docs/AUTOMATED_TESTING.md).

## Implemented in 0.1.0

| Addition | User-visible behavior |
| --- | --- |
| Local browser control panel | Overview, settings, updates, start/stop, readable activity; no command-line use in the packaged app |
| Windows launcher and packaging | No-console executable, portable distribution, optional installer with desktop/Start shortcuts |
| Computer roles | Sender, receiver, or both, using one application |
| Saved validated settings | Addresses, ports, input numbers, and advanced timing saved per Windows user |
| Background operation | Closing the browser leaves automation running; explicit stop/exit controls |
| Sender stop notification | Stopping a reachable sender tells its receiver to cancel pending work; if unreachable, the normal timeout applies |
| Connection health | Independently identifies PlayoutONE read failures, receiver communication failures, sender expiry, and unavailable vMix status |
| Persistent operator warnings | Visible in the open dashboard and saved to rotating logs; no external notifications |
| Keep-output policy | Cancel pending switches upon detecting a failed connection; no fallback input or automatic studio return |
| Fresh recovery | Discard stale source information and restart confirmation after a source/link failure |
| Verified output | Show the input actually reported by vMix; distinguish requested, simulated, awaiting-confirmation, and confirmed switches |
| Safe initial test mode | New installations start in test mode with automation stopped |
| Test-mode agreement | A test sender cannot switch a live receiver, or vice versa |
| Authenticated machine link | A shared per-installation connection key is required; UI stays loopback-only |
| Local API protection | Host/origin validation and a per-process session token for local controls |
| Persistent activity log | Human-readable activity with rotation; connection keys are never logged |
| In-app update implementation | Feed/version checks, release notes, download, checksum and pinned publisher verification, and installer launch while automation is stopped |
| Regression and integration tests | Original timing semantics and the approved changes tested with fake broadcast endpoints |

## Intentional changes from the original behavior

1. **On PlayoutONE read failure:** original client retained and resent its confirmed state. New client discards confirmation, sends an unhealthy-source signal, and waits for fresh stable playback after recovery.
2. **On missing client:** original server had no timeout. New receiver cancels pending work after the configured timeout (45 seconds by default), keeps output, and warns.
3. **On unreadable vMix status:** original server could switch anyway. New server cancels pending work, keeps output, and waits for fresh status plus a fresh command.
4. **On switch request failure:** the outcome is shown as unknown; the app waits for a fresh state instead of blindly retrying every two seconds. It does not claim that the output definitely remained unchanged if a command may already have reached vMix.
5. **Health messages:** new five-second health messages supplement the unchanged 30-second state resend, allowing source health to be reported separately from its last confirmed playback state.
6. **Wire protocol:** authenticated JSON `POST /signal` and detailed `GET /status` replace unauthenticated `/playing` and `/idle`. **Update both ends together; the original sender/server are not wire-compatible with the new app.** Core state-to-input behavior is unchanged.
7. **Test mode:** original client sent nothing. New test client sends explicitly marked test health/state messages to a matching test receiver; neither side may issue a live switch through that pair.
8. **Initial defaults:** localhost addresses replace the original hard-coded public deployment address; test mode defaults on; listener access defaults to this computer. Configure separate-computer network access explicitly.
9. **Timing of status reads:** the new app monitors vMix once per second while idle and retains 200 ms checks while waiting for an ad end. The original worker checked its command state every 200 ms but read vMix only when deciding whether to leave ads. Normal command handling can therefore add up to roughly one second of polling delay.
10. **Input validation:** both configured vMix inputs must exist before switches are allowed. An already active target is not faded to again.

## Preserved

Position-change detection; two frozen polls; five-second confirmation; playing → ads and idle → studio; 30-second state resend; 500 ms fade; ad-start grace; end margin; ad title/position change detection; original ad-wait deadline; and no continuous reassertion against manual vMix changes.

## Distribution setup still required

- A production HTTPS update feed and reachable installer downloads.
- A trusted Windows code-signing certificate, pinned in the build, and signed installers.
- Real PlayoutONE/vMix rehearsal and station-specific settings.

These are prerequisites for deployment, not completed features. The preview accurately displays that update delivery is unconfigured.

## Outside the initial scope

Ad scheduling, media management, manual ad-trigger buttons, automatic return-to-studio on failure, backup-output policies, remote browser administration, crash watchdogs, external notifications, unattended update installation, and automatic rollback.
