from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import sync_notebook as entry


class SelectedSourceTests(unittest.TestCase):
    def test_pinned_readme_and_matching_source(self):
        tag = "tested"
        base = f"{entry.PUBLIC}{tag}/"
        readme = f"[Download the selected contest notebook]({base}{entry.NAME})"
        def asset(name, content):
            return {"name": name, "state": "uploaded", "browser_download_url": base + name,
                    "digest": "sha256:" + sha256(content).hexdigest(), "size": len(content)}
        book = asset(entry.NAME, b"tested notebook")
        source = asset("practice-source.tar.gz", b"tested source")
        metadata = {"tag_name": tag, "draft": False, "assets": [book, source]}
        with patch.dict(entry.os.environ, {"GH_TOKEN": ""}), patch.object(entry, "fetch") as fetch:
            fetch.return_value = json.dumps(metadata).encode()
            selected = entry.selected_release(readme=readme, include_source=True)
            self.assertEqual(selected["source"], sha256(b"tested source").hexdigest())
            fetch.assert_called_once_with(f"https://api.github.com/repos/{entry.REPOSITORY}/releases/tags/{tag}")
            source["browser_download_url"] = base + "unrelated.tar.gz"
            fetch.return_value = json.dumps(metadata).encode()
            with self.assertRaises(ValueError):
                entry.selected_release(readme=readme, include_source=True)
            self.assertNotIn("source", entry.selected_release(readme=readme))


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
