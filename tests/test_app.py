import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from tms.app import Application, LocalServer, make_handler
from tms.config import Settings, load_settings, save_settings
from tms.updates import validate_manifest, version_tuple


class SettingsTests(unittest.TestCase):
    def valid(self, **changes):
        return {**Settings(connection_key="a" * 24).to_dict(), **changes}

    def test_settings_persist_without_changing_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            first = load_settings(path)
            self.assertNotIn("dry_run", first.to_dict())
            self.assertEqual(first.delay_seconds, 5)
            first.ads_input = "8"
            save_settings(path, first)
            loaded = load_settings(path)
            self.assertEqual(loaded.ads_input, "8")
            self.assertEqual(loaded.connection_key, first.connection_key)

    def test_invalid_inputs_are_rejected(self):
        for changed in ({"vmix_url": "file:///private"}, {"vmix_url": "http://user:pass@localhost"}, {"vmix_url": "http://localhost:bad"}, {"delay_seconds": float("nan")}, {"listen_port": True}, {"ads_input": "1"}, {"connection_key": "short"}, {"connection_timeout": 30}, {"receiver_url": "http://remote:5050"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                Settings.from_dict(self.valid(**changed))

    def test_malformed_existing_settings_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text("bad json")
            with self.assertRaises(ValueError):
                load_settings(path.parent)
            self.assertEqual(path.read_text(), "bad json")

    def test_legacy_settings_retire_mode_and_preserve_all_other_values(self):
        for old_mode in (True, False):
            with self.subTest(old_mode=old_mode), tempfile.TemporaryDirectory() as folder:
                directory = Path(folder)
                current = self.valid(ads_input="8", delay_seconds=7.0)
                old = {**current, "dry_run": old_mode}
                original = json.dumps(old, indent=2).encode("utf-8")
                (directory / "settings.json").write_bytes(original)
                migrated = load_settings(directory)
                self.assertEqual(migrated.to_dict(), current)
                self.assertEqual(json.loads((directory / "settings.json").read_text()), current)
                self.assertEqual((directory / "settings.pre-0.1.2.json").read_bytes(), original)
                self.assertEqual(load_settings(directory).to_dict(), current)
                self.assertEqual((directory / "settings.pre-0.1.2.json").read_bytes(), original)

    def test_invalid_legacy_settings_are_not_migrated_or_overwritten(self):
        for changes in ({"dry_run": "yes"}, {"dry_run": True, "ads_input": "1"}):
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as folder:
                directory = Path(folder)
                path = directory / "settings.json"
                original = json.dumps(self.valid(**changes)).encode()
                path.write_bytes(original)
                with self.assertRaises(ValueError):
                    load_settings(directory)
                self.assertEqual(path.read_bytes(), original)
                self.assertFalse((directory / "settings.pre-0.1.2.json").exists())


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = Application(Path(self.temp.name))
        self.server = LocalServer(("127.0.0.1", 0), make_handler(self.app))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.app.close()
        self.temp.cleanup()

    def request(self, path, payload=None, token=True, **headers):
        if token:
            headers["X-TMS-Token"] = self.app.token
        body = None if payload is None else json.dumps(payload).encode()
        request = urllib.request.Request(self.url + path, data=body, headers=headers)
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())

    def test_launch_is_stopped_and_does_not_contact_broadcast_endpoints(self):
        status = self.request("/api/status")
        self.assertFalse(status["running"])
        self.assertEqual(status["vmix"], "inactive")
        self.assertNotIn("dry_run", status)
        self.assertNotIn("dry_run", self.request("/api/settings"))

    def test_hidden_mode_cannot_be_enabled_through_settings_api(self):
        settings = {**self.app.settings.to_dict(), "dry_run": True}
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/api/settings", settings)
        self.assertEqual(error.exception.code, 400)
        self.assertNotIn("dry_run", self.app.settings.to_dict())

    def test_mutations_require_session_token(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/api/start", {}, token=False)
        self.assertEqual(error.exception.code, 403)

    def test_cross_origin_requests_are_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/api/settings", self.app.settings.to_dict(), Origin="https://example.com")
        self.assertEqual(error.exception.code, 403)

    def test_dns_rebinding_host_is_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/api/session", token=False, Host="evil.example")
        self.assertEqual(error.exception.code, 403)

    def test_settings_saved_through_api(self):
        settings = self.app.settings.to_dict()
        settings["ads_input"] = "9"
        self.request("/api/settings", settings)
        self.assertEqual(self.request("/api/settings")["ads_input"], "9")

    def test_unknown_path_cannot_read_local_files(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("/../settings.json")
        self.assertEqual(error.exception.code, 404)

    def test_unconfigured_update_feed_is_honest(self):
        self.assertEqual(self.request("/api/status")["updates"]["phase"], "unconfigured")
        with self.assertRaises(urllib.error.HTTPError):
            self.request("/api/updates/check", {})


class UpdateTests(unittest.TestCase):
    def test_version_order_is_numeric(self):
        self.assertGreater(version_tuple("0.10.0"), version_tuple("0.9.9"))

    def test_update_manifest_requires_https_and_checksum(self):
        valid = {"version": "0.2.0", "installer_url": "https://updates.example.com/setup.exe", "sha256": "a" * 64}
        self.assertEqual(validate_manifest(valid), valid)
        for changed in ({"installer_url": "http://updates.example.com/setup.exe"}, {"sha256": "bad"}, {"version": "latest"}, {"installer_url": "https://user:password@updates.example.com/setup.exe"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                validate_manifest({**valid, **changed})


if __name__ == "__main__":
    unittest.main()
