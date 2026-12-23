"""Operator-controlled updates from a publisher-configured HTTPS feed."""
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__


def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d+\.\d+\.\d+", value):
        raise ValueError("The update version must have three numbers, such as 0.1.0.")
    return tuple(int(part) for part in value.split("."))


def require_https(value):
    if not isinstance(value, str):
        raise ValueError("The update address is invalid.")
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise ValueError("Updates require an HTTPS address without credentials.")
    return value


def validate_manifest(data):
    if not isinstance(data, dict):
        raise ValueError("The update feed is invalid.")
    version_tuple(data.get("version"))
    require_https(data.get("installer_url"))
    if not isinstance(data.get("sha256"), str) or not re.fullmatch(r"[0-9a-fA-F]{64}", data["sha256"]):
        raise ValueError("The update is missing a valid checksum.")
    if not isinstance(data.get("notes", ""), str) or len(data.get("notes", "")) > 20000:
        raise ValueError("The release notes are invalid.")
    return data


def verify_installer(path, expected_hash, trusted_thumbprints):
    with path.open("rb") as source:
        digest = hashlib.sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest().lower() != expected_hash.lower():
        raise ValueError("The downloaded update did not match its checksum.")
    if os.name != "nt":
        raise ValueError("Update installation is supported on Windows only.")
    command = "$signature = Get-AuthenticodeSignature -LiteralPath $env:TMS_UPDATE_FILE; @{status=[string]$signature.Status; thumbprint=[string]$signature.SignerCertificate.Thumbprint} | ConvertTo-Json -Compress"
    environment = dict(os.environ, TMS_UPDATE_FILE=str(path))
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, timeout=60, env=environment, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    signature = json.loads(result.stdout)
    trusted = {value.upper() for value in trusted_thumbprints}
    if signature.get("status") != "Valid" or signature.get("thumbprint", "").upper() not in trusted:
        raise ValueError("Windows could not verify this update as signed by the configured publisher.")


class Updates:
    def __init__(self, directory, bundle_root, event):
        self.directory = directory / "updates"
        self.event = event
        self.lock = threading.Lock()
        self.manifest = None
        self.staged = None
        self.config = {}
        config_path = bundle_root / "release-feed.json"
        if config_path.exists():
            self.config = json.loads(config_path.read_text(encoding="utf-8"))
            require_https(self.config.get("feed_url"))
            pins = self.config.get("publisher_thumbprints", [])
            if not isinstance(pins, list) or not pins or any(not isinstance(pin, str) or not re.fullmatch(r"[A-Fa-f0-9]{40}", pin) for pin in pins):
                raise ValueError("Configure a trusted update publisher certificate before distribution.")
        self.status = {"current_version": __version__, "phase": "idle" if self.config else "unconfigured", "message": "Check for a new version." if self.config else "Update delivery has not been configured for this build.", "available_version": None, "notes": "", "can_install": bool(getattr(sys, "frozen", False) and os.name == "nt")}

    def snapshot(self):
        with self.lock:
            return dict(self.status)

    def set_status(self, **values):
        with self.lock:
            self.status.update(values)

    def begin(self, action):
        with self.lock:
            if not self.config:
                raise ValueError("The publisher must configure an update feed before updates are available.")
            if self.status["phase"] in ("checking", "downloading", "installing"):
                raise ValueError("An update operation is already in progress.")
            if action == "download" and self.manifest is None:
                raise ValueError("Check for updates first.")
            self.status.update(phase="checking" if action == "check" else "downloading", message="Checking for updates…" if action == "check" else "Downloading and verifying the update…")
        threading.Thread(target=self.perform, args=(action,), daemon=True).start()

    def perform(self, action):
        try:
            if action == "check":
                request = urllib.request.Request(self.config["feed_url"], headers={"User-Agent": "TMS-User-Interface", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(request, timeout=15) as response:
                    require_https(response.geturl())
                    body = response.read(65537)
                    if len(body) > 65536:
                        raise ValueError("The update feed is too large.")
                    manifest = validate_manifest(json.loads(body))
                self.staged = None
                if version_tuple(manifest["version"]) <= version_tuple(__version__):
                    self.manifest = None
                    self.set_status(phase="current", message="You have the latest version.", available_version=None, notes="")
                else:
                    self.manifest = manifest
                    self.set_status(phase="available", message="An update is available. Install it when automation is stopped.", available_version=manifest["version"], notes=manifest.get("notes", ""))
            else:
                manifest = dict(self.manifest)
                self.directory.mkdir(parents=True, exist_ok=True)
                destination = self.directory / f"TMS-Setup-{manifest['version']}.exe"
                temporary = destination.with_suffix(".download")
                try:
                    request = urllib.request.Request(manifest["installer_url"], headers={"User-Agent": "TMS-User-Interface"})
                    with urllib.request.urlopen(request, timeout=30) as response, temporary.open("wb") as output:
                        require_https(response.geturl())
                        total = 0
                        while True:
                            chunk = response.read(1024 * 1024)
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > 250 * 1024 * 1024:
                                raise ValueError("The installer is larger than the supported update limit.")
                            output.write(chunk)
                    verify_installer(temporary, manifest["sha256"], self.config["publisher_thumbprints"])
                    os.replace(temporary, destination)
                finally:
                    if temporary.exists():
                        temporary.unlink()
                self.staged = destination
                self.set_status(phase="ready", message="Update verified. Stop automation before installing.")
                self.event("An update was downloaded and its publisher verified.")
        except Exception:
            self.set_status(phase="error", message="The update could not be checked or verified. Your installed version has not changed. Check the connection or contact the maintainer.")
            self.event("Update operation failed. The installed version is unchanged.", "warning")

    def install(self):
        with self.lock:
            if self.status["phase"] != "ready" or not self.staged or not self.status["can_install"]:
                raise ValueError("A verified Windows update is not ready to install.")
            self.status.update(phase="installing", message="Opening the installer. This interface will close; reopen it after installation.")
        try:
            verify_installer(self.staged, self.manifest["sha256"], self.config["publisher_thumbprints"])
            subprocess.Popen([str(self.staged), "/SP-", "/NORESTART"], cwd=str(self.directory), close_fds=True)
        except Exception:
            self.set_status(phase="error", message="The installer could not be started. Your installed version has not changed.")
            raise ValueError("Unable to start the verified installer.") from None
