from hashlib import sha256
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import sync_notebook as entry


class SelectedSourceTests(unittest.TestCase):
    def test_normal_sync_uses_the_readme_from_the_advertised_main_commit(self):
        revision = "a" * 40
        tag = "new-player"
        url = f"{entry.PUBLIC}{tag}/{entry.NAME}"
        package = b"new notebook"
        digest = sha256(package).hexdigest()
        readme = f"[Download the selected contest notebook]({url})".encode()
        head = {"object": {"type": "commit", "sha": revision}}
        release = {"tag_name": tag, "draft": False, "assets": [
            {"name": entry.NAME, "state": "uploaded", "browser_download_url": url,
             "size": len(package), "digest": "sha256:" + digest}]}
        with patch.object(entry, "release_metadata", side_effect=[json.dumps(head), json.dumps(release)]) as metadata:
            with patch.object(entry, "fetch", return_value=readme) as fetch:
                selected = entry.selected_release()
        self.assertEqual(selected["notebook"], digest)
        self.assertEqual([c.args[0] for c in metadata.call_args_list], [
            f"repos/{entry.REPOSITORY}/git/ref/heads/main", f"repos/{entry.REPOSITORY}/releases/tags/{tag}"])
        fetch.assert_called_once_with(f"https://raw.githubusercontent.com/{entry.REPOSITORY}/{revision}/README.md")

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
        with patch.object(entry.shutil, "which", return_value=None), patch.object(entry, "fetch") as fetch:
            fetch.return_value = json.dumps(metadata).encode()
            selected = entry.selected_release(readme=readme, include_source=True)
            self.assertEqual(selected["source"], sha256(b"tested source").hexdigest())
            fetch.assert_called_once_with(f"https://api.github.com/repos/{entry.REPOSITORY}/releases/tags/{tag}")
            source["browser_download_url"] = base + "unrelated.tar.gz"
            fetch.return_value = json.dumps(metadata).encode()
            with self.assertRaises(ValueError):
                entry.selected_release(readme=readme, include_source=True)
            self.assertNotIn("source", entry.selected_release(readme=readme))

    def test_existing_cli_session_reads_public_metadata_without_exported_token(self):
        endpoint = "repos/lucronn/sdcp/releases/tags/tested"
        with (patch.dict(entry.os.environ, {"GH_TOKEN": ""}),
              patch.object(entry.shutil, "which", return_value="/usr/bin/gh"),
              patch.object(entry.subprocess, "check_output", return_value=b"public release") as cli,
              patch.object(entry, "fetch") as web):
            self.assertEqual(entry.release_metadata(endpoint), b"public release")
            self.assertEqual(cli.call_args.args[0], ["gh", "api", "--hostname", "github.com", endpoint])
            web.assert_not_called()

    def test_unconfigured_cli_keeps_public_http_working(self):
        endpoint = "repos/lucronn/sdcp/releases/tags/tested"
        with (patch.dict(entry.os.environ, {"GH_TOKEN": ""}),
              patch.object(entry.shutil, "which", return_value="/usr/bin/gh"),
              patch.object(entry.subprocess, "check_output", side_effect=subprocess.CalledProcessError(1, "gh")),
              patch.object(entry, "fetch", return_value=b"public release") as web):
            self.assertEqual(entry.release_metadata(endpoint), b"public release")
            web.assert_called_once_with("https://api.github.com/" + endpoint)
            with patch.dict(entry.os.environ, {"GH_TOKEN": "example"}), self.assertRaises(subprocess.CalledProcessError):
                entry.release_metadata(endpoint)
            self.assertEqual(web.call_count, 1)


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
