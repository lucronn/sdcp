"""An interrupted local upgrade must preserve the current runner and its existing files."""

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from install import install


class PracticeInstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "project"
        (self.project / "tests").mkdir(parents=True)
        registry = self.project / "runs/verified-notebooks"
        registry.mkdir(parents=True)
        (registry / "current.ipynb").write_bytes(b"notebook")
        release = self.root / "release/mac"
        release.mkdir(parents=True)
        content = {}
        for key, folder in (("previous", self.project), ("release", release)):
            content[key] = {}
            for name in ("practice_timing.py", "practice_notebook.py"):
                raw = (key + " " + name).encode()
                (folder / name).write_bytes(raw)
                content[key][name] = hashlib.sha256(raw).hexdigest()
        tests = b"new test"
        (self.root / "test_reply_clocks.py").write_bytes(tests)
        nb = hashlib.sha256(b"notebook").hexdigest()
        ids = {
            "hosts": {"mac": content},
            "notebook": nb,
            "test_sha256": hashlib.sha256(tests).hexdigest(),
        }
        self.new = content["release"]
        (self.root / "identity.json").write_text(json.dumps(ids))
        row = {
            "errors": 0,
            "turns": 1,
            "independent": {"turns": 1},
            "clocks": {"paired": 1},
        }
        games = {
            k: {"game": row}
            for k in ("mac-witness", "mac-release-witness", "linux-witness")
        }
        (self.root / "qualification.json").write_text(
            json.dumps({"notebook": nb, "suites": {"mac": 1}, "games": games})
        )

    def test_rollback_then_retry(self):
        actual = os.replace

        def fail_at_runner(src, dst):
            if dst == self.project / "practice_notebook.py":
                raise OSError("simulated interrupted install")
            return actual(src, dst)

        with (
            patch.object(os, "replace", side_effect=fail_at_runner),
            self.assertRaises(OSError),
        ):
            install(self.project, self.root, "mac")
        self.assertEqual(
            (self.project / "practice_timing.py").read_bytes(),
            b"previous practice_timing.py",
        )
        self.assertFalse((self.project / "tests/test_reply_clocks.py").exists())
        result = install(self.project, self.root, "mac")
        self.assertEqual(result, install(self.project, self.root, "mac"))
        for name, digest in self.new.items():
            self.assertEqual(result["installed"][name], digest)

    def test_unrelated_edit_survives_preflight(self):
        path = self.project / "practice_notebook.py"
        path.write_text("another edit")
        with self.assertRaises(AssertionError):
            install(self.project, self.root, "mac", check=True)
        self.assertEqual(path.read_text(), "another edit")
