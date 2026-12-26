import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from kaggle.api.kaggle_api_extended import KaggleApi
from qualify import SAVES, metadata, read, rehearse_request, verify_hosted, verify_selection
from stage import METADATA, NAME


class EntryTests(unittest.TestCase):
    def setUp(self):
        self.pin = read(SAVES / "packed-native/selection.json")
        self.expected = read(SAVES / "packed-native/hosted.json")

    def test_exact_code_endpoint_and_explicit_version(self):
        request, command = rehearse_request(KaggleApi(), "example/contest", 1, self.pin["notebook"])
        self.assertEqual(request["filename"], "submission.parquet")
        self.assertIn("submit-notebook", request["endpoint"])
        self.assertEqual(command[command.index("-k")+1], "example/contest")
        self.assertEqual(command[command.index("-v")+1], "1")
        for version in (None, 0, True, "1"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                rehearse_request(KaggleApi(), "example/contest", version, self.pin["notebook"])

    def test_changed_hosted_source_version_or_output_fails(self):
        verify_hosted(self.expected, self.expected, self.pin)
        for changed in ({"version": 2}, {"returned_sha256": "0"*64},
                        {"output": {}}, {"status": "RUNNING"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                verify_hosted({**self.expected, **changed}, self.expected, self.pin)

    def test_refuses_raw_placeholder_wrong_account_and_stale_release(self):
        with TemporaryDirectory() as temp:
            bundle = Path(temp)
            owner = "example"
            (bundle / METADATA).write_text(json.dumps(metadata(owner, self.pin)))
            (bundle / NAME).write_bytes((SAVES / "packed-native/hosted-placeholder.parquet").read_bytes())
            for release, user in ((self.pin, owner), (self.pin, "other"), ({**self.pin, "release": "old"}, owner)):
                with self.subTest(user=user, release=release["release"]), self.assertRaises(ValueError):
                    verify_selection(bundle, release, self.pin, user)


if __name__ == "__main__":
    unittest.main()
