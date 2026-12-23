# Supplied script update review — 0.1.5

The working application is in `tms/`. The root `.txt` files are reference scripts and are not executed by the app. [View the supplied before/after diff](SUPPLIED_SCRIPT_DIFF.patch); the deployment address is replaced with a non-routable example hostname throughout.

## Sender: the functional fix

| Setting | Original sender | Updated sender and new app defaults |
| --- | --- | --- |
| Playback polling | 1 second | 0.5 seconds |
| Frozen position checks before idle | 2 | 3 |
| Playing confirmation delay | 5 seconds | 0 seconds |
| Idle confirmation delay | 5 seconds | 8 seconds |
| Confirmed-state resend | 30 seconds | 30 seconds |

The updated sender confirms playing as soon as position movement is detected, while requiring idle to persist for eight seconds. This avoids the original five-second delay entering ads and tolerates longer gaps between playback items before requesting studio. The app now exposes separate **Ads confirmation delay** and **Studio confirmation delay** fields under Advanced timing.

The eight-second delay begins **after** idle detection. With the default polling and three frozen checks, that is approximately 1.5 seconds of unchanged position plus 8 seconds, before the existing receiver ad-finish rules are applied. Network/response time and receiver polling also add latency. A zero ads delay means no extra confirmation wait, not zero end-to-end switching time.

Existing default-valued settings upgrade to the revised defaults. An old single delay other than five seconds is copied to both new delay fields; customized polling and frozen-check values are retained. Values equal to the old defaults cannot be distinguished from deliberately selected identical values, so those values are upgraded. Review Advanced timing after updating if those old values were intentional. An exact pre-migration backup is saved as `settings.pre-0.1.5.json`; connection addresses, keys, and input assignments are retained. Automation still starts stopped.

## Receiver: incomplete pasted line

The supplied updated receiver contains no substantive change to its logic. Its last line was truncated to `.serve_foreve`, which would raise `AttributeError` instead of starting the HTTP server. The project reference copy restores `.serve_forever()` from the original. The exact received file is retained in the private backup, and the diff shows the truncation as received.

The application has its own receiver implementation and was not affected by that pasted-file error.

## Other findings

- Both supplied sender versions retain the last confirmed state after a failed PlayoutONE read and can resend that stale state. The app already discards it, reports the loss, and waits for fresh playback information; that protection remains.
- Both supplied receiver versions can switch despite a failed vMix status read. The app already cancels pending work and holds output instead; that protection remains.
- The standalone receiver permits unauthenticated requests unless its optional IP allowlist is configured. The app already uses a shared connection key. The link should still use a trusted private network or VPN because plain HTTP does not encrypt it.
- A configured, signed production update feed is still needed for in-app distribution. Making the repository public does not configure that service.
- Automated checks use fake equipment. Actual station addresses, vMix input assignments, playlist/audio behavior, and a supervised hardware rehearsal remain necessary.

## Public repository preparation

Exact originals and the previous Git history were backed up privately. The old GitHub repository is retained as a private archive so old downloadable builds and logs are not published. The public repository has sanitized history at the usual project URL. Public reference files retain the supplied logic, with the deployment address redacted; the updated receiver also contains the documented one-line repair. The checksums in `originals/SHA256SUMS.json` describe the redacted public baseline files.
