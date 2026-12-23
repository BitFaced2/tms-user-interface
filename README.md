# TMS User Interface

A Windows control panel for the existing **PlayoutONE → vMix ad automation**. Broadcasters can enter settings, start or stop automation, monitor connections, and read activity without using a command line.

**[Download the latest Windows release](https://github.com/BitFaced2/tms-user-interface/releases/latest)** — choose the `TMS-Setup` installer under **Assets**. No Python or Node.js is required. The **Source code** ZIPs are for developers.

**Added:** browser interface, saved settings, connection-loss warnings, cancellation of pending switches when a connection fails, verified vMix output status, persistent logs, light/dark themes, a custom application icon, and operator-controlled update support. [Every addition and deliberate behavior change is recorded here.](ADDED_FEATURES.md)

The supplied scripts are preserved privately byte-for-byte. Public copies in [`originals/`](originals/) and the root `.txt` files have the deployment address replaced with an example hostname; public Git history is sanitized too. The working application lives in `tms/`. This is an independent wrapper/refactor of those scripts, not an official PlayoutONE or vMix product. [Review the updated scripts, diff, and fixes.](docs/SCRIPT_REVIEW.md)

![The TMS overview screen, with automation stopped](docs/overview.png)

## First use on Windows

1. Install [TMS-Setup-0.1.7.exe](https://github.com/BitFaced2/tms-user-interface/releases/download/v0.1.7/TMS-Setup-0.1.7.exe), or extract the entire [portable Windows ZIP](https://github.com/BitFaced2/tms-user-interface/releases/download/v0.1.7/TMS-User-Interface-0.1.7-Windows.zip). Open **TMS User Interface** from the desktop shortcut or run `TMS User Interface.exe` in the extracted folder.
2. The interface opens at `http://127.0.0.1:8765`. No Python, Node.js, or terminal is required for a packaged build.
3. Open **Settings**. Select **Both** if PlayoutONE and vMix are on this computer, **Sender** for a PlayoutONE-only computer, or **Receiver** for a vMix-only computer.
4. Enter the addresses and vMix input numbers. Save the settings.
5. Review the settings with your studio technician, then choose **Start automation**. This starts normal operation and sends vMix switching commands as playback changes.
6. Check the connection indicators and the output reported by vMix. Use **Stop automation** when finished.

Automation starts **stopped** on every application launch, including after an update. Closing the browser does **not** stop it. Use **Stop automation** to stop; use **Exit application** after stopping to close the background app. Opening the shortcut again reopens the existing instance.

The overview uses compact spacing to fit typical desktop windows. Settings, expanded sections, warnings, and smaller windows can scroll as needed; controls are never hidden to force the page to fit.

Use the **Light/Dark** button at the top right to change appearance. The initial theme follows your computer's preference; your selection is then remembered in this browser. [Dark-theme preview](docs/overview-dark.png). A browser extension may still recolor the page; exclude `http://127.0.0.1:8765` from that extension if you want the app's own colors.

For development on this computer, the generated browser files are committed: double-click `launch.pyw` with Python 3.10+ installed. See [development](#development) if changing the interface.

## Separate computers

On the vMix computer, choose **Receiver**, enable the vMix Web Controller, set **Receiver access** to **Other computers on the network**, and configure the ads/studio inputs. Allow the configured receiver TCP port (default `5050`) through Windows Firewall on the appropriate **private** network. The app does not modify firewall or router rules.

On the PlayoutONE computer, choose **Sender**. Enter the receiver's private address and port, and copy the receiver's **connection key** into the sender's settings. Keep both computers on the same application version.

Use a trusted private network or VPN. The connection key authenticates signals but does not encrypt plain HTTP. No public port forwarding is required on a shared private network; do not expose the receiver directly to the internet. If your approved network design uses a forwarded port, the sender's external port may differ from the receiver's local listening port, as in the originals.

Use **one sender per receiver**. Multiple concurrent senders would compete for the same output. This first version does not arbitrate multiple sources.

The browser control panel is accessible only on the local computer. The receiver's separate network endpoint accepts automation signals; it does not expose settings or the control panel.

## Preserved automation behavior

- Detect playback from changes in `GET CURRENT PLAYER POSITION_MS`, checked every 0.5 seconds by default.
- Following the updated sender, three unchanged position checks indicate idle. Playing has no added confirmation delay; idle must persist for eight seconds before requesting studio.
- `playing` requests vMix **ads input 5**; `idle` requests **studio input 1**. Both input numbers are configurable.
- Transition with a **500 ms Fade**.
- When returning to studio, normally finish the current ad: retain the original **100 ms start grace**, **700 ms end margin**, next-item/restart detection, and remaining-duration-plus-five-second safety deadline.
- Repeat confirmed state messages every **30 seconds** without repeatedly forcing the same switch. Manual vMix changes are not continuously overridden by repeated identical messages.

The scripts infer that PlayoutONE playback means an ad break. They do not identify ads, schedule breaks, load media, or manage the vMix playlist. Configure playback and audio behavior in the broadcast software.

## Connection loss

**Keep the current output and notify the monitor. No automatic return to studio and no backup input.** Keeping the current output means leaving vMix's input selection alone; media continues under its existing settings and may finish or loop.

- An unsuccessful PlayoutONE read resets playback confirmation and reports an unhealthy source. It never retransmits a stale playback command.
- The receiver cancels pending switches when told the source is unhealthy, when sender signals time out, or when vMix status cannot be read.
- Stopping the sender also reports an unhealthy source to the receiver, canceling pending work when the receiver can be reached. Stop both computers for maintenance.
- Five-second health messages supplement the original 30-second state resend. The sender timeout defaults to **45 seconds**. A severed link cannot be detected instantly; a previously accepted action may complete before a failure is detected. Already transmitted commands cannot be undone.
- Failed HTTP reads have bounded timeouts. Playback confirmation starts over after PlayoutONE or receiver communication recovers.
- vMix status recovery alone does not execute a discarded request. A fresh state message is needed.
- Persistent warnings appear in the open control panel and the log. This version does not send email, SMS, or Windows desktop notifications while the browser is closed.
- If the app itself crashes, it cannot notify through its own interface. An already open page reports loss of the local app; there is no separate watchdog.

Unlike the original server, the new app does **not** attempt to switch anyway when the vMix status read fails. This is an intentional change required by the agreed connection-loss policy.

## Updates

The app includes an **Updates** screen, version checks, release notes, a download action, checksum verification, Windows Authenticode publisher verification, and an operator-triggered installer launch. Packaged apps with a configured feed check at startup. Updates never install automatically, and installation is blocked while local automation is running.

**The initial preview has no production update feed or signing certificate configured.** Its Updates screen explicitly says so. A maintainer must configure the signed release channel before installations can receive in-app updates; this is not yet an operational distribution service. See [release setup](docs/RELEASING.md).

Stop automation on both computers before updating. An installer may restart the app; vMix stays running. Settings and logs are outside the installation directory and are preserved. Automation remains stopped afterward. The packaged app cannot enforce a maintenance window on another computer. Keep the previous installer for manual rollback; automatic rollback is not implemented.

**Upgrading to 0.1.2:** close the app and run the new installer on both computers. The former test-mode setting is removed automatically; addresses, keys, inputs, and timing are retained. An exact copy of the previous settings is saved as `settings.pre-0.1.2.json` in the data directory. There is no mode selection: starting automation always runs normal operation. The installed package includes a short [operator guide](docs/OPERATOR_GUIDE.md); development and testing documentation stays in this repository.

**Upgrading to 0.1.5:** the old default timing becomes 0.5-second polling, three frozen checks, zero added delay entering ads, and an eight-second idle confirmation delay. A customized old delay is copied to both new delay fields. Custom polling/frozen-check values are retained; values equal to old defaults are upgraded. Review Advanced timing if needed. Old settings are backed up to `settings.pre-0.1.5.json` before migration. The app remains stopped until you start it.

## Files and data

| Location | Purpose |
| --- | --- |
| `originals/` | Public baseline scripts with deployment address redacted, and matching integrity manifest |
| `tms/` | Python automation, settings, local API, update support |
| `ui/app.ts` | TypeScript interface behavior |
| `web/` | HTML, CSS, and compiled browser JavaScript |
| `tests/` | Behavior, local API, fake-device integration, and browser checks |
| `packaging/`, `scripts/` | Windows packaging and release templates |
| `%LOCALAPPDATA%\TMS User Interface\settings.json` | This user's saved settings and connection key |
| `%LOCALAPPDATA%\TMS User Interface\activity.log` | Rotating activity logs, up to roughly 4 MB total |

Per-computer settings and connection keys are not committed to GitHub. The deployment address is removed from public files and history. Exact supplied originals and older builds are kept privately; the app uses localhost defaults.

## Development

Runtime: **Python 3.10+**, standard library only. Interface: TypeScript, HTML, CSS; no runtime JavaScript dependencies or external fonts/services.

```powershell
npm ci
npm run build
python -m tms.app
```

The server binds only to `127.0.0.1`. Use `--no-browser` or `--port 8876` for development. `TMS_DATA_DIR` can point to an isolated settings/log directory for testing.

```powershell
python -m unittest discover -s tests -v
npx playwright install chromium
npm run test:ui
```

Tests use simulated/local HTTP endpoints. They do not contact a real PlayoutONE or vMix installation. Real broadcast interoperability still needs a supervised rehearsal.

The current automated suite includes **67 Python checks and 13 browser checks**, including interface loading with incorrect Windows file-type mappings, original HTTP command encoding, complete ad breaks, separate confirmation delays, short playback gaps, lost connections, recovery, settings migration, theme preferences, separate sender/receiver instances, and closing/reopening the browser while automation continues. [See the simulation coverage and commands.](docs/AUTOMATED_TESTING.md)

The app uses the existing Total Media Sports sidebar logo and a custom red-and-blue broadcast monitor icon for Windows shortcuts, the executable, installer, and browser tab. [Brand asset provenance and icon generation prompt](docs/BRANDING.md).

To build the no-console Windows app:

```powershell
python -m pip install -r requirements-build.txt
./scripts/build.ps1
# Optional installer; requires Inno Setup 6:
./scripts/build.ps1 -Installer
```

Build on Windows with 64-bit Python. Distribute the entire generated app folder or its ZIP, not just the EXE. GitHub Actions verifies the Windows build and produces unsigned preview artifacts; it does not publish releases or install updates on broadcasters' computers.
