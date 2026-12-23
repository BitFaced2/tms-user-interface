# Total Media Sports — Broadcast automation

## Open the app

Use the **TMS User Interface** desktop shortcut. Your browser opens the control panel. Automation stays stopped until you choose **Start automation**.

## Set up this computer

1. Open **Settings**.
2. Choose the computer's role: **Sender** for PlayoutONE, **Receiver** for vMix, or **Both** when both programs run on this computer.
3. Enter the connection addresses and the ads/studio input numbers supplied by your studio technician.
4. When using separate computers, copy the receiver's connection key into the sender's settings. Keep both computers on the same application version.
5. Choose **Save settings**. Your settings are retained between sessions and updates.

The receiver must be reachable on the configured port, and the vMix Web Controller must be enabled. Ask the studio technician for help with network or firewall settings. Advanced timing normally does not need changing.

The revised timing defaults check playback every half-second and request ads as soon as movement is detected. Three unchanged checks indicate idle, followed by an eight-second confirmation delay before requesting studio. The current ad may still need to finish. Advanced timing has separate ads and studio confirmation delays.

## Run automation

The **Light/Dark** button at the top right changes the interface's appearance. It follows your computer's preference initially, then remembers your selection in this browser. It does not affect automation. If a browser extension changes the colors too, turn that extension off for this app's local address.

Open **Overview** and choose **Start automation**. Normal operation monitors PlayoutONE and sends vMix switching commands. Check that the connections are responding.

- When PlayoutONE plays, the app requests the ads input.
- When PlayoutONE becomes idle, it requests the studio input, normally waiting for the current ad to finish first.
- The output panel shows the input reported by vMix. Recent activity explains requests and confirmed switches.

Choose **Stop automation** when you want the app to stop controlling the handoff. Stopping does not request an output change.

## If a connection is lost

The warning stays on screen. The app leaves the current vMix input selected and cancels pending actions after detecting the failure. Existing media continues according to its vMix settings. Check the indicated connection or contact the studio monitor.

Once the connection recovers, automation resumes using fresh playback information. If vMix cannot be reached, the app cannot verify its output; check vMix directly.

## Close or update

Closing the browser tab leaves automation running. Reopen the desktop shortcut to return to the control panel. To close the app completely, stop automation and choose **Exit application**.

Use **Updates** when an update is available. Stop automation on both computers before installation, close the app when requested, and reopen it afterward. Your saved settings and activity logs remain in place. If update delivery is unavailable, use the installer supplied by your maintainer.
