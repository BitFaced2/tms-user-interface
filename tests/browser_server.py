"""Disposable app and fake equipment for Playwright; no production settings used."""
import json
import mimetypes
import socket
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulator import BroadcastSimulator
from tms.app import Application, LocalServer, make_handler
from tms.config import Settings


def unused_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    # Exercise all browser flows with incorrect OS MIME mappings. These changes
    # affect only this test process, never the registry or the installed app.
    mimetypes.init()
    for extension in (".js", ".css"):
        mimetypes.add_type("text/plain", extension)
    with tempfile.TemporaryDirectory(prefix="tms-browser-test-") as directory:
        simulator = BroadcastSimulator()
        app = Application(Path(directory))
        base_handler = make_handler(app)

        def reset():
            app.stop()
            simulator.reset()
            port = unused_port()
            app.save(Settings(playout_url=simulator.url + "/playout", vmix_url=simulator.url + "/vmix", listen_port=port,
                              receiver_url=f"http://127.0.0.1:{port}", connection_key="simulation-only-connection-key",
                              poll_seconds=0.2, play_delay_seconds=0.2, idle_delay_seconds=0.2, resend_seconds=5, connection_timeout=15).to_dict())

        class Handler(base_handler):
            def do_GET(self):
                if self.path == "/__test/simulator":
                    if self.allowed():
                        self.reply(200, simulator.snapshot())
                else:
                    super().do_GET()

            def do_POST(self):
                if self.path not in ("/__test/reset", "/__test/simulator"):
                    return super().do_POST()
                if not self.allowed():
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 2048:
                        raise ValueError("Invalid test command.")
                    payload = json.loads(self.rfile.read(length))
                    if self.path == "/__test/reset":
                        reset()
                    else:
                        simulator.configure(payload)
                    self.reply(200, simulator.snapshot())
                except ValueError as exc:
                    self.reply(400, {"error": str(exc)})

        server = LocalServer(("127.0.0.1", 8876), Handler)
        app.shutdown = server.shutdown
        try:
            reset()
            server.serve_forever(poll_interval=0.2)
        except KeyboardInterrupt:
            pass
        finally:
            app.close()
            server.server_close()
            simulator.close()


if __name__ == "__main__":
    main()
