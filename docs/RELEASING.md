# Windows release and in-app update setup

The preview includes update code but deliberately ships without an update source or trusted publisher certificate. The interface reports **Update delivery has not been configured for this build**. Do not describe this as a deployed automatic-update service.

## One-time maintainer setup

1. Choose a stable HTTPS address for a small JSON feed and signed installers. This can be an approved internal HTTPS host. The current updater does not authenticate to private GitHub Releases; do not embed a GitHub access token in the app or make the private source repository public just to host updates.
2. Obtain an appropriate Windows code-signing certificate and signing workflow. Protect its private key outside the repository.
3. Copy `packaging/release-feed.example.json` to root-level `release-feed.json`. Set the real feed URL and allowed Authenticode signer certificate thumbprint(s). This file is ignored by Git and bundled at build time. Publisher pins cannot be supplied by an untrusted downloaded manifest.
4. Install Python, Node.js, PyInstaller, and Inno Setup 6 on a Windows build machine. Build with `./scripts/build.ps1 -Installer`.
5. Sign the executable/installer using your established signing service or Windows SDK SignTool. Windows must report a valid signature from the pinned publisher. Test the installer's signature on a broadcaster-equivalent machine.

When a certificate will rotate, ship a release trusting both old and new certificates before changing the signing certificate. Never remove signature verification to work around a failed update.

## Each release

1. Update `tms/__init__.py`, `package.json`/lockfile, the changelog, and the additions ledger. Version numbers use three numeric components, e.g. `0.2.0`.
2. Run the tests and build. Verify the packaged app on Windows and rehearse with real broadcast software before station deployment.
3. Sign the final installer. **Compute its SHA-256 after signing**; a pre-signing checksum will not match.
4. Publish the installer, then a feed matching `packaging/update-manifest.example.json` with version, HTTPS installer URL, SHA-256, and plain-text release notes.
5. Test check → download → verify → install from the previous packaged version. Test a corrupt download and an installer signed by an unapproved publisher; both must be refused.
6. Retain the previous signed installer and settings backup for manual rollback. There is no automatic rollback.

The downloader enforces a 250 MB size limit, HTTPS, a SHA-256 match, a valid Windows Authenticode signature, and a pinned publisher. It verifies the staged installer again immediately before launch. Source/development runs cannot install updates.

## Operator update procedure

Stop automation on both participating computers. Download the update from **Updates**, then choose **Install update**. The Windows installer opens and TMS closes. vMix is not stopped or changed by the updater. Finish the installer, reopen TMS, review connections/settings, and start automation again. Settings and logs remain in `%LOCALAPPDATA%\TMS User Interface`, outside the installation folder.

If a download or verification fails, the installed version is unchanged. If installation itself fails, use the prior installer; the app does not promise transactional rollback of an external installer.

## GitHub

The private source repository is `BitFaced2/tms-user-interface`. Its verification workflow produces **unsigned preview build artifacts**, not production updates. Publishing a GitHub release alone does not activate the updater.

Suggested repository description:

> Windows UI for PlayoutONE/vMix ad automation. Adds saved settings, connection warnings, verified status, logs, and operator-controlled update support. Original scripts preserved.
