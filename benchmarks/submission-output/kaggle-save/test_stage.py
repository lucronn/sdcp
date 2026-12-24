import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from stage import METADATA, NAME, stage


class StageTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "upload"
        self.book = b'{"cells": []}\n'
        self.pin = dict(notebook=sha256(self.book).hexdigest(), size=len(self.book),
                        url="https://example.invalid/notebook", release="example")
        fetch = patch("stage.fetch", return_value=self.book)
        self.fetch = fetch.start()
        self.addCleanup(fetch.stop)

    def prepare(self):
        return stage(self.folder, "sdcpformatcheck", self.pin)

    def test_retry_preserves_exact_files(self):
        first = self.prepare()
        self.assertEqual(first, self.prepare())
        self.fetch.assert_called_once_with(self.pin["url"])
        self.assertEqual({x.name for x in self.folder.iterdir()}, {METADATA, NAME})
        self.assertEqual((self.folder / NAME).read_bytes(), self.book)

    def test_conflicting_inputs_are_left_intact(self):
        self.prepare()
        metadata = self.folder / METADATA
        altered = json.loads(metadata.read_bytes())
        altered["enable_internet"] = True
        original = metadata.read_bytes()
        metadata.write_text(json.dumps(altered))
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            self.prepare()
        self.assertEqual(json.loads(metadata.read_bytes()), altered)
        metadata.write_bytes(original)
        book = self.folder / NAME
        book.write_bytes(b"other notebook")
        with self.assertRaisesRegex(ValueError, "Notebook differs"):
            self.prepare()
        self.assertEqual(book.read_bytes(), b"other notebook")

    def test_incorrect_download_never_creates_an_upload(self):
        self.fetch.return_value = b"wrong release"
        with self.assertRaisesRegex(ValueError, "Notebook differs"):
            self.prepare()
        self.assertFalse(self.folder.exists())

    def test_an_unrelated_output_is_left_alone(self):
        self.folder.mkdir()
        note = self.folder / "notes.md"
        note.write_text("my notes")
        with self.assertRaisesRegex(ValueError, "different files"):
            self.prepare()
        self.assertEqual(list(self.folder.iterdir()), [note])
