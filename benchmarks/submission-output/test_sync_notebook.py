from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import sync_notebook as entry


class NotebookEntryTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.project = Path(scratch.name)
        self.registry = self.project / "runs/verified-notebooks"
        self.current = self.registry / "current.ipynb"
        self.data = b"published notebook"
        self.selected = {
            "release": "tested",
            "notebook": sha256(self.data).hexdigest(),
            "size": len(self.data),
            "url": "https://example.invalid/tested",
        }
        remote = patch.object(entry, "selected_release", return_value=self.selected)
        remote.start()
        self.addCleanup(remote.stop)

    def test_fresh_check_and_repeat_install(self):
        with self.assertRaises(ValueError):
            entry.sync(self.project, check=True)
        self.assertFalse(self.registry.exists())
        with patch.object(entry, "fetch", return_value=self.data) as download:
            self.assertTrue(entry.sync(self.project)["changed"])
            target = self.current.readlink()
            self.assertEqual(
                target, Path("by-sha256") / (self.selected["notebook"] + ".ipynb")
            )
            self.assertEqual(self.current.read_bytes(), self.data)
            self.assertFalse(entry.sync(self.project)["changed"])
            self.assertFalse(entry.sync(self.project, check=True)["changed"])
            download.assert_called_once_with(self.selected["url"])

    def test_keep_older_regular_entry_and_its_bytes(self):
        self.registry.mkdir(parents=True)
        self.current.write_bytes(b"older entry")
        with patch.object(entry, "fetch", return_value=self.data):
            entry.sync(self.project)
        old = (
            self.registry
            / "by-sha256"
            / (sha256(b"older entry").hexdigest() + ".ipynb")
        )
        self.assertEqual(old.read_bytes(), b"older entry")
        self.assertEqual(self.current.read_bytes(), self.data)

    def test_bad_download_or_bad_archive_preserves_previous_link(self):
        self.registry.mkdir(parents=True)
        (self.registry / "older.ipynb").write_bytes(b"older entry")
        self.current.symlink_to("older.ipynb")
        with (
            patch.object(entry, "fetch", return_value=b"incorrect"),
            self.assertRaises(ValueError),
        ):
            entry.sync(self.project)
        self.assertEqual(self.current.readlink(), Path("older.ipynb"))
        target = self.registry / "by-sha256" / (self.selected["notebook"] + ".ipynb")
        self.assertFalse(target.exists())
        target.write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            entry.sync(self.project)
        self.assertEqual(self.current.read_bytes(), b"older entry")

    def test_unusable_archive_cannot_become_the_current_entry(self):
        archive = self.registry / "by-sha256" / (self.selected["notebook"] + ".ipynb")
        archive.mkdir(parents=True)
        with self.assertRaises(ValueError):
            entry.sync(self.project)
        self.assertFalse(self.current.is_symlink())


if __name__ == "__main__":
    unittest.main()
