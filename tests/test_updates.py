import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tms.updates import Updates, verify_installer


class PublisherVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "update.exe"
        self.path.write_bytes(b"test installer bytes, never executed")
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.pin = "A" * 40

    def tearDown(self):
        self.temp.cleanup()

    def test_modified_download_is_rejected_before_signature_check(self):
        with patch("tms.updates.subprocess.run") as signature_check:
            with self.assertRaisesRegex(ValueError, "checksum"):
                verify_installer(self.path, "0" * 64, [self.pin])
            signature_check.assert_not_called()

    def test_correct_checksum_is_not_enough_without_trusted_signer(self):
        for status, signer in (("NotSigned", ""), ("HashMismatch", self.pin), ("Valid", "B" * 40)):
            with self.subTest(status=status, signer=signer):
                response = SimpleNamespace(stdout=json.dumps({"status": status, "thumbprint": signer}))
                with patch("tms.updates.subprocess.run", return_value=response), self.assertRaisesRegex(ValueError, "publisher"):
                    verify_installer(self.path, self.digest, [self.pin])

    def test_valid_pinned_publisher_is_accepted(self):
        response = SimpleNamespace(stdout=json.dumps({"status": "Valid", "thumbprint": self.pin.lower()}))
        with patch("tms.updates.subprocess.run", return_value=response) as verify:
            verify_installer(self.path, self.digest, [self.pin])
            self.assertEqual(verify.call_args.kwargs["env"]["TMS_UPDATE_FILE"], str(self.path))

    def test_missing_feed_never_downloads_or_installs(self):
        updates = Updates(Path(self.temp.name), Path(self.temp.name), lambda *_: None)
        with self.assertRaises(ValueError):
            updates.begin("check")
        with self.assertRaises(ValueError):
            updates.install()


if __name__ == "__main__":
    unittest.main()
