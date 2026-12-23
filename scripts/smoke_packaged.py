"""Check the Windows executable in an isolated profile, with automation stopped."""
import json
import os
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path


def main():
    executable = Path(__file__).resolve().parent.parent / "dist" / "TMS User Interface" / "TMS User Interface.exe"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as directory:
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
                assert not status["running"] and status["dry_run"]
            for path in ("/", "/app.js", "/styles.css", "/brand.css", "/tms-logo.png", "/tms-icon.png"):
                with urllib.request.urlopen(base + path) as response:
                    assert response.status == 200 and response.read()
            second = subprocess.run(args, env=environment, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10)
            assert second.returncode == 0
            assert process.poll() is None
            request = urllib.request.Request(base + "/api/quit", data=b"{}", headers=headers)
            with urllib.request.urlopen(request) as response:
                assert response.status == 200
            assert process.wait(timeout=10) == 0
            print("Packaged Windows app passed: stopped startup, test mode, all browser assets, single instance, clean exit.")
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
