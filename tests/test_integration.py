"""Real HTTP integration against local fake broadcast endpoints only."""
import json
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from tms.config import Settings
from tms.engine import Engine
from tms.state import State


def available_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Broadcast:
    def __init__(self):
        self.position = 0
        self.active = "1"
        self.fail_playout = False
        self.playout_queries = []
        self.switches = []
        broadcaster = self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                parts = urlsplit(self.path)
                query = parse_qs(parts.query)
                if parts.path == "/playout":
                    broadcaster.playout_queries.append(parts.query)
                    # A percent-decoding endpoint need not implement form-style '+' decoding.
                    if unquote(parts.query) != "c=GET CURRENT PLAYER POSITION_MS":
                        self.send_error(400)
                        return
                    if broadcaster.fail_playout:
                        self.send_error(503)
                        return
                    broadcaster.position += 1000
                    body = f"1\t{broadcaster.position}\tTest ad\tArtist".encode()
                else:
                    if "Function" in query:
                        broadcaster.active = query["Input"][0]
                        broadcaster.switches.append((query["Function"][0], broadcaster.active, query["Duration"][0]))
                    body = f'<vmix><active>{broadcaster.active}</active><inputs><input number="1" title="Studio" state="Running"/><input number="5" title="Test ad" state="Running" position="1000" duration="10000"/></inputs></vmix>'.encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self, *_): pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = State(Path(self.temp.name))
        self.broadcast = Broadcast()
        port = self.broadcast.server.server_port
        receiver_port = available_port()
        settings = Settings(playout_url=f"http://127.0.0.1:{port}/playout", vmix_url=f"http://127.0.0.1:{port}/vmix", receiver_url=f"http://127.0.0.1:{receiver_port}", listen_port=receiver_port, connection_key="test-connection-key-12345", poll_seconds=0.2, play_delay_seconds=0.2, idle_delay_seconds=0.2)
        self.engine = Engine(settings, self.state)

    def tearDown(self):
        self.engine.stop()
        self.broadcast.close()
        self.state.close()
        self.temp.cleanup()

    def wait_for(self, predicate):
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            if predicate(): return
            time.sleep(0.05)
        self.fail("Timed out waiting for the integration condition.")

    def test_end_to_end_switch_verification_and_source_failure(self):
        self.engine.launch()
        self.wait_for(lambda: self.state.snapshot()["last_switch"] and self.state.snapshot()["last_switch"].get("verified"))
        self.assertEqual(self.broadcast.switches, [("Fade", "5", "500")])
        self.assertEqual(self.state.snapshot()["active_input"], "5")
        self.broadcast.fail_playout = True
        self.wait_for(lambda: "sender" in self.state.snapshot()["warnings"])
        self.assertIsNone(self.engine.desired)
        self.assertEqual(self.broadcast.switches, [("Fade", "5", "500")])
        self.assertEqual(self.broadcast.active, "5")

    def test_playout_request_preserves_the_supplied_scripts_percent_encoding(self):
        response = self.engine.io.playout()
        self.assertEqual(response.split("\t")[1], "1000")
        self.assertEqual(self.broadcast.playout_queries, ["c=GET%20CURRENT%20PLAYER%20POSITION_MS"])

    def test_receiver_rejects_wrong_connection_key_and_legacy_commands(self):
        self.engine.launch()
        url = self.engine.settings.receiver_url
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(url + "/status")
        self.assertEqual(error.exception.code, 401)
        request = urllib.request.Request(url + "/playing", headers={"Authorization": "Bearer " + self.engine.settings.connection_key})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request)
        self.assertEqual(error.exception.code, 404)

    def test_receiver_status_exposes_actual_output_without_mode_fields(self):
        self.engine.launch()
        self.wait_for(lambda: self.state.snapshot()["last_switch"] and self.state.snapshot()["last_switch"].get("verified"))
        request = urllib.request.Request(self.engine.settings.receiver_url + "/status", headers={"Authorization": "Bearer " + self.engine.settings.connection_key})
        with urllib.request.urlopen(request) as response:
            status = json.load(response)
        self.assertEqual(status["active_input"], "5")
        self.assertEqual(status["vmix"], "connected")
        self.assertNotIn("test_mode", status)
        self.assertNotIn("dry_run", status)


if __name__ == "__main__":
    unittest.main()
