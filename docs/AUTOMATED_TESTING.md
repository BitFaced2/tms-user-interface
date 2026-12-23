# Automated broadcast simulations

Studio or game equipment is not needed to run the automated suite. Test code supplies local PlayoutONE and vMix HTTP responses, uses isolated temporary settings/logs, and records every simulated Fade command. It never contacts real broadcast software.

## Coverage in 0.1.7

**67 Python checks and 13 browser checks.** The Windows CI workflow runs both suites and checks the packaged executable. Browser screenshots are captured during the automated run.

| Scenario | What is checked |
| --- | --- |
| Original timing and transitions | Position-change detection, frozen polls, confirmation delay, 500 ms fade, ad-start grace, ad-end margin, next-item detection, and original wait deadline |
| PlayoutONE HTTP command | Original `%20`-encoded spaces are sent; fake endpoints reject incorrect commands rather than returning playback data for every request |
| Updated sender timing | 0.5-second polling, three frozen checks, immediate playing confirmation, eight-second idle confirmation, short-gap rejection, fresh recovery, and persistence of separate delay controls |
| Complete repeated breaks | 25 virtual-time studio → ads → studio cycles, exactly two switches per cycle, with no duplicates from repeated state messages |
| End-to-end browser operation | Start the app, detect playback, show the actual simulated input, wait for the ad, then verify the return to studio |
| Resumed playback during return | Cancel the pending studio return and keep ads selected |
| PlayoutONE loss during an ad | Cancel pending return, hold the input even if the ad reaches its end, and show a persistent warning |
| Recovery | A healthy heartbeat alone cannot replay discarded work; fresh playback state is required |
| Sender timeout | Cancel stale work, including a signal that expires during a slow vMix status read |
| vMix loss or invalid XML | Display unverified/unavailable status and issue no speculative switching commands |
| Lost switch acknowledgment | Treat the outcome as unknown and avoid blindly repeating the command |
| Separate computers | Separate sender/receiver engine instances communicate over real local HTTP; stopping the sender cancels the receiver's pending return |
| Removed operator mode | No mode controls or messages in any operator view; no mode setting in the API; legacy simulated messages cannot switch output |
| Settings migration | Old mode flag removed; old timing defaults upgraded and custom delays preserved; exact backups retained, repeated loading safe, invalid legacy settings left untouched |
| Browser closed and reopened | Background automation keeps running and the connection warning is still visible on reopening |
| Settings and interface | Persistence, disabled edits while running, unsaved changes, local-app disconnection, desktop/mobile layouts, and loaded TMS branding |
| Windows file-type mappings | All allowlisted assets retain correct content types even with incorrect OS mappings; the browser suite runs with scripts/styles mapped to plain text in the isolated test process; packaged assets retain correct types and `nosniff` |
| Light/dark theme | System-based default, remembered selection across reloads and navigation, system changes respecting the saved choice, and usable controls when browser storage is blocked |
| Local API and updates | Origin/session checks, input validation, update-feed validation, corrupt download rejection, and trusted signer verification checks |
| Packaged Windows app | Fresh and upgraded profiles start stopped without a mode setting; all browser assets, operator-only documentation, existing-instance detection, and clean exit |

The 25-cycle check uses a virtual clock; it is a repeatability check, not a long-duration hardware soak test. The full browser tests exercise real HTTP requests and background threads against fake equipment. Some test intervals are shortened to keep the suite quick; the original default timing is covered separately by the Python tests.

For the 0.1.3 layout change, an additional browser inspection confirmed the stopped overview fits without page scrolling at 1920×960, 1440×900, 1366×768, 1366×680, and 1280×720 CSS pixels. At 1024×768 and 390×844 the page scrolls vertically without horizontal overflow. Expanded advanced settings remain reachable by scrolling. Warnings and unusually long content may require additional space.

## Run locally

For 0.1.7, a separate before/after reproduction used installed Microsoft Edge 159.0.4402.72 with JavaScript and CSS deliberately mapped to plain text in the test server process. Before the fix, Edge blocked both file types and the Settings button did not open its view. After the fix, Edge reported no console errors, rendered the styled page, and opened Settings. No Windows registry settings were changed. This confirms the app defect and correction; it does not establish the station's actual file associations or validate its Windows 10 installation.

```powershell
python -m unittest discover -s tests -v
npm ci
npm run build
npx playwright install chromium
npm run test:ui
```

After building the Windows executable:

```powershell
python scripts/smoke_packaged.py
```

`tests/browser_server.py` is a **test harness only**. Its `/__test/*` controls are not part of `tms/app.py`, are never bundled, and are not available in the installed application. Each browser test resets a temporary app profile; production settings are not changed.

## Still requires real equipment

Actual PlayoutONE/vMix versions and response formats; the correct studio/ad input assignments; playlist playback/audio behavior; real networking and Windows Firewall; and a supervised rehearsal of the broadcast handoff. The production signed-update channel also remains unconfigured. Simulations do not establish those deployment facts.
