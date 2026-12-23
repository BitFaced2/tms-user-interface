# Additions to the supplied scripts

This ledger separates preserved automation from additions and intentional changes. The baseline is `originals/ad_auto_client.txt` and `originals/ad_auto_server.txt`. Their deployment address is redacted for public distribution; exact originals are retained privately.

## Changed in 0.1.7

- Make interface file types independent of Windows file associations so browsers can load the styles and button logic consistently.
- Add regression coverage for incorrect file-type mappings and packaged response headers. No new operator controls or changes to broadcast behavior.
- This corrects a reproduced interface-loading bug; confirmation on the reporting station's Windows 10 PC remains pending.

## Changed in 0.1.6

- Restore the original sender's percent-encoded HTTP command format for PlayoutONE compatibility.
- Tighten the simulator and HTTP integration coverage so playback responses require the expected command.
- No new operator controls or timing changes. The reported studio detection failure remains unconfirmed pending installation details.

## Changed in 0.1.5

- Apply the supplied sender revision: 0.5-second polling, three frozen checks, separate confirmation delays (ads 0 seconds, studio 8 seconds), and the existing 30-second resend interval.
- Expose both delays in Advanced timing. Upgrade old default-valued settings; preserve customized values, mapping a custom legacy delay to both new fields. Save an exact settings backup before migration.
- Repair the truncated final call in the updated standalone receiver reference. The working app receiver was unaffected.
- Retain the app's connection-loss protections, authenticated link, verified output, and existing ad-finish behavior.
- Publish sanitized code and history while retaining exact originals and old build artifacts privately. [Full script comparison and review](docs/SCRIPT_REVIEW.md).

## Added in 0.1.4

- Light/dark theme button in the top-right corner. Initially follows the system color preference, then remembers the operator's selection per browser. Changing themes does not alter automation settings or interrupt operation.
- Native dark styling for all views, forms, warnings, dialogs, and status indicators. The compact layout remains unchanged.
- Custom broadcast monitor icon in TMS red, blue, charcoal, and white, used for the browser tab, executable, installer, desktop shortcut, and Start menu shortcut. Shortcuts explicitly reference the installed icon file. Existing source logos remain preserved.
- No changes to automation or connection handling. Browser recoloring extensions can still override page appearance.

## Changed in 0.1.3

- Remove the top-right computer-role badge and the two introductory lines above the overview. Computer role is still configured in Settings.
- Compact the overview spacing, with additional adjustments for shorter desktop windows. Keep normal scrolling for expanded settings, warnings, and smaller screens; the sidebar can scroll in short windows too.
- No changes to automation, connection handling, or saved settings.

## Changed in 0.1.2

- Remove the operator test-mode checkbox, badge, banner, simulated-switch messages, and runtime simulation path. **Start automation** always runs normal operation; every launch still starts stopped.
- Automatically remove the obsolete saved mode flag, retaining all other settings and an exact backup of the old settings file. Reject simulated messages from older senders instead of converting them into switching commands.
- Include only a concise operator guide in the Windows package. Remove previously bundled development documents during installer upgrades. Original scripts, addition history, and automated tests remain preserved in GitHub.
- Keep the original playback/ad-end rules and agreed connection-loss behavior unchanged.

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
| Verified output | Show the input actually reported by vMix; distinguish requested, awaiting-confirmation, and confirmed switches; simulation display removed in 0.1.2 |
| Initial test mode (removed in 0.1.2) | Historically defaulted to simulated operation; now normal operation only, still stopped on launch |
| Test-mode agreement (superseded in 0.1.2) | Historically required matching modes; now rejects simulated messages from old senders |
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
7. **Historical test mode (removed in 0.1.2):** versions 0.1.0–0.1.1 sent marked health/state messages to a matching receiver without switching. Current operation has no mode selection and refuses legacy simulated messages.
8. **Initial defaults:** localhost addresses replace the original hard-coded public deployment address; automation starts stopped; listener access defaults to this computer. Configure separate-computer network access explicitly.
9. **Timing of status reads:** the new app monitors vMix once per second while idle and retains 200 ms checks while waiting for an ad end. The original worker checked its command state every 200 ms but read vMix only when deciding whether to leave ads. Normal command handling can therefore add up to roughly one second of polling delay.
10. **Input validation:** both configured vMix inputs must exist before switches are allowed. An already active target is not faded to again.

## Preserved

Position-change detection; playing → ads and idle → studio; 30-second state resend; 500 ms fade; ad-start grace; end margin; ad title/position change detection; original ad-wait deadline; and no continuous reassertion against manual vMix changes. The original two-frozen-poll/five-second timing was superseded by the supplied sender revision in 0.1.5, as recorded above.

## Distribution setup still required

- A production HTTPS update feed and reachable installer downloads.
- A trusted Windows code-signing certificate, pinned in the build, and signed installers.
- Real PlayoutONE/vMix rehearsal and station-specific settings.

These are prerequisites for deployment, not completed features. The preview accurately displays that update delivery is unconfigured.

## Outside the initial scope

Ad scheduling, media management, manual ad-trigger buttons, automatic return-to-studio on failure, backup-output policies, remote browser administration, crash watchdogs, external notifications, unattended update installation, and automatic rollback.
