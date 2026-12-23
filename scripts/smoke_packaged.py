"""Check the Windows executable in an isolated profile, with automation stopped."""
import json
import os
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path


def check_profile(executable, legacy=False):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as directory:
        profile = Path(directory)
        previous = {"role": "both", "connection_key": "packaged-upgrade-connection-key", "ads_input": "8", "studio_input": "1", "delay_seconds": 7, "dry_run": True}
        original = json.dumps(previous, indent=2).encode("utf-8")
        if legacy:
            (profile / "settings.json").write_bytes(original)
        environment = dict(os.environ, TMS_DATA_DIR=directory)
        args = [str(executable), "--no-browser", "--port", str(port)]
        process = subprocess.Popen(args, env=environment, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = time.monotonic() + 20
            while True:
                try:
                    with urllib.request.urlopen(base + "/api/session", timeout=1) as response:
                        token = json.load(response)["token"]
                    break
                except OSError:
                    if time.monotonic() >= deadline or process.poll() is not None:
                        raise RuntimeError("Packaged app did not start.")
                    time.sleep(0.2)
            headers = {"X-TMS-Token": token}
            with urllib.request.urlopen(urllib.request.Request(base + "/api/status", headers=headers)) as response:
                status = json.load(response)
                assert not status["running"] and "dry_run" not in status
            with urllib.request.urlopen(urllib.request.Request(base + "/api/settings", headers=headers)) as response:
                settings = json.load(response)
                assert "dry_run" not in settings
            saved = json.loads((profile / "settings.json").read_text(encoding="utf-8"))
            assert "dry_run" not in saved and "delay_seconds" not in saved
            if legacy:
                assert (profile / "settings.pre-0.1.2.json").read_bytes() == original
                assert (profile / "settings.pre-0.1.5.json").read_bytes() == original
                assert settings["play_delay_seconds"] == settings["idle_delay_seconds"] == 7
                for key, value in previous.items():
                    if key not in ("dry_run", "delay_seconds"):
                        assert settings[key] == saved[key] == value
            else:
                assert (settings["poll_seconds"], settings["frozen_polls"], settings["play_delay_seconds"], settings["idle_delay_seconds"]) == (0.5, 3, 0, 8)
            assets = {
                "/": "text/html", "/app.js": "text/javascript", "/theme.js": "text/javascript",
                "/styles.css": "text/css", "/brand.css": "text/css",
                "/tms-logo.png": "image/png", "/tms-icon.png": "image/png",
                "/tms-automation-icon.png": "image/png", "/favicon.ico": "image/png",
            }
            for path, content_type in assets.items():
                with urllib.request.urlopen(base + path) as response:
                    content = response.read()
                    assert response.status == 200 and content
                    assert response.headers.get_content_type() == content_type
                    assert response.headers["X-Content-Type-Options"] == "nosniff"
                    if path in ("/", "/app.js"):
                        for removed in (b"dry_run", b"test-banner", b"mode-badge", b"Test mode", b"simulated"):
                            assert removed not in content
            second = subprocess.run(args, env=environment, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10)
            assert second.returncode == 0
            assert process.poll() is None
            request = urllib.request.Request(base + "/api/quit", data=b"{}", headers=headers)
            with urllib.request.urlopen(request) as response:
                assert response.status == 200
            assert process.wait(timeout=10) == 0
            label = "legacy settings upgrade" if legacy else "fresh settings"
            print(f"Packaged Windows app passed ({label}): stopped startup, normal operation only, browser assets, single instance, clean exit.")
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)


def main():
    package = Path(__file__).resolve().parent.parent / "dist" / "TMS User Interface"
    executable = package / "TMS User Interface.exe"
    assert (package / "tms-automation.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
    guide = (package / "README.md").read_text(encoding="utf-8")
    assert "Start automation" in guide and "test" not in guide.lower()
    for development_file in ("tests", "docs", "ADDED_FEATURES.md", "CHANGELOG.md"):
        assert not (package / development_file).exists()
    check_profile(executable)
    check_profile(executable, legacy=True)


if __name__ == "__main__":
    main()
