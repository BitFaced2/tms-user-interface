import argparse
import hmac
import json
import os
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .config import Settings, data_directory, load_settings, save_settings
from .engine import Engine
from .state import State
from .updates import Updates


def bundle_root():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


class Application:
    def __init__(self, directory=None):
        self.directory = directory or data_directory()
        self.settings = load_settings(self.directory)
        self.state = State(self.directory)
        self.engine = None
        self.lock = threading.RLock()
        self.token = secrets.token_urlsafe(32)
        self.updates = Updates(self.directory, bundle_root(), self.state.event)
        self.shutdown = lambda: None
        self.state.event("Interface ready. Automation is stopped.")

    def status(self):
        return {**self.state.snapshot(), "version": __version__, "role": self.settings.role, "updates": self.updates.snapshot()}

    def start(self):
        with self.lock:
            if self.engine is not None:
                raise ValueError("Automation is already running or is still stopping.")
            if self.updates.snapshot()["phase"] == "installing":
                raise ValueError("An update is being installed.")
            engine = Engine(self.settings, self.state)
            engine.launch()
            self.engine = engine

    def stop(self):
        with self.lock:
            if self.engine:
                self.engine.stop()
                self.engine = None

    def save(self, values):
        with self.lock:
            if self.engine:
                raise ValueError("Stop automation before changing settings.")
            settings = Settings.from_dict(values)
            save_settings(self.directory, settings)
            self.settings = settings
            self.state.event("Settings saved.")

    def close(self):
        self.stop()
        self.state.close()


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def reply(self, code, value, content_type="application/json; charset=utf-8"):
            body = json.dumps(value).encode("utf-8") if not isinstance(value, bytes) else value
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (ConnectionResetError, BrokenPipeError):
                pass

        def allowed(self, require_token=True):
            port = self.server.server_address[1]
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin")
            if host not in hosts or (origin and origin not in {f"http://{host}" for host in hosts}) or self.headers.get("Sec-Fetch-Site") == "cross-site":
                self.reply(403, {"error": "Open the interface from its local desktop shortcut."})
                return False
            provided = self.headers.get("X-TMS-Token", "").encode()
            if require_token and not hmac.compare_digest(provided, app.token.encode()):
                self.reply(403, {"error": "Refresh the interface and try again."})
                return False
            return True

        def do_GET(self):
            if not self.allowed(require_token=self.path.startswith("/api/") and self.path != "/api/session"):
                return
            if self.path == "/api/session":
                return self.reply(200, {"token": app.token, "application": "TMS User Interface"})
            if self.path == "/api/status":
                return self.reply(200, app.status())
            if self.path == "/api/settings":
                return self.reply(200, app.settings.to_dict())
            # Windows registry MIME mappings vary by computer. Incorrect script/style
            # types are blocked by browsers under nosniff, so declare our asset types.
            static = {
                "/": ("index.html", "text/html; charset=utf-8"),
                "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                "/theme.js": ("theme.js", "text/javascript; charset=utf-8"),
                "/styles.css": ("styles.css", "text/css; charset=utf-8"),
                "/brand.css": ("brand.css", "text/css; charset=utf-8"),
                "/tms-logo.png": ("tms-logo.png", "image/png"),
                "/tms-icon.png": ("tms-icon.png", "image/png"),
                "/tms-automation-icon.png": ("tms-automation-icon.png", "image/png"),
                "/favicon.ico": ("tms-automation-icon.png", "image/png"),
            }
            if self.path not in static:
                return self.reply(404, {"error": "Not found."})
            filename, content_type = static[self.path]
            path = bundle_root() / "web" / filename
            if not path.exists():
                return self.reply(503, {"error": "The interface assets have not been built. Run npm run build."})
            return self.reply(200, path.read_bytes(), content_type)

        def do_POST(self):
            if not self.allowed():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 16384:
                    raise ValueError("Invalid request size.")
                body = json.loads(self.rfile.read(length))
                if self.path == "/api/start":
                    app.start()
                elif self.path == "/api/stop":
                    app.stop()
                elif self.path == "/api/settings":
                    app.save(body)
                elif self.path == "/api/updates/check":
                    app.updates.begin("check")
                elif self.path == "/api/updates/download":
                    app.updates.begin("download")
                elif self.path == "/api/updates/install":
                    with app.lock:
                        if app.engine:
                            raise ValueError("Stop automation before installing an update. The output will be left unchanged.")
                        app.updates.install()
                    threading.Timer(1, app.shutdown).start()
                elif self.path == "/api/quit":
                    with app.lock:
                        if app.engine:
                            raise ValueError("Stop automation before exiting the application.")
                    threading.Timer(0.5, app.shutdown).start()
                else:
                    return self.reply(404, {"error": "Not found."})
                self.reply(200, {"ok": True})
            except (ValueError, TypeError, TimeoutError) as exc:
                self.reply(400, {"error": str(exc)})
            except OSError:
                self.reply(409, {"error": "Unable to start or save. Check that the receiver port is free and the settings folder is writable."})
            except Exception:
                app.state.event("An operation could not be completed. Check settings and retry.", "warning")
                self.reply(500, {"error": "The operation could not be completed. Check the activity log."})

        def log_message(self, *_):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description="TMS broadcaster interface")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}/"
    # Bind before loading settings, so a second shortcut launch cannot change a running instance.
    try:
        server = LocalServer(("127.0.0.1", args.port), BaseHTTPRequestHandler)
    except OSError:
        from .network import fetch
        try:
            session = json.loads(fetch(url + "api/session"))
            if session.get("application") != "TMS User Interface":
                raise ValueError("Another application is using the interface port.")
        except Exception:
            raise RuntimeError("Port 8765 is unavailable. Close the other application or choose another port.") from None
        if not args.no_browser:
            webbrowser.open(url)
        return
    app = None
    try:
        app = Application()
        server.RequestHandlerClass = make_handler(app)
        app.shutdown = server.shutdown
        if not args.no_browser:
            threading.Timer(0.3, lambda: webbrowser.open(url)).start()
        if app.updates.config:
            app.updates.begin("check")
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if app:
            app.close()


if __name__ == "__main__":
    main()
