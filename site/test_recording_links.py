import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import GH, MD, relative, render_entries, render_site
from check import Document


class RecordingLinks(unittest.TestCase):
    def test_the_page_carries_its_own_downloadable_catalog(self):
        title = "Two <printed> rows & a café price"
        entry = dict(id="milestone-two-rows", title=title, recordings=["replay-rows"], html="")
        film = dict(id="replay-rows", title=title, key="rows.mp4", kind="Video", seconds=10,
                    entries=[entry["id"]], poster="rows.jpg", url="rows.mp4", original="rows.mp4")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            render_site(root, [entry], [film], [], [], "abc123")
            page = Document()
            page.feed((root / "index.html").read_text())
            exported = json.loads((root / "catalog.json").read_text())
            self.assertNotIn("<", page.catalog_json)
            self.assertEqual(json.loads(page.catalog_json), exported)
            self.assertEqual(exported["milestones"][0]["title"], title)
            self.assertEqual(page.featured, exported["milestones"][0]["recordings"])

    def test_github_file_links_play_the_same_recording_once(self):
        path = "media/demo run.mp4"
        links = [
            f"{GH}/blob/main/media/demo%20run.mp4?raw=true",
            f"{GH}/blob/refs/heads/main/media/demo%20run.mp4",
        ]
        entry = {
            "id": "milestone-demo",
            "title": "Demo",
            "tokens": MD.parse(" ".join(f"[Watch]({url})" for url in links)),
            "recordings": [],
            "directories": [],
        }
        film = {"id": "replay-demo", "entries": []}
        with TemporaryDirectory() as out:
            render_entries([entry], {path}, {path: film}, "1234", Path(out))
        self.assertEqual(entry["recordings"], [film["id"]])
        self.assertEqual(film["entries"], [entry["id"]])
        self.assertEqual(entry["html"].count('data-play="replay-demo"'), 2)
        self.assertIsNone(relative(f"{GH}/blob/another-branch/media/demo.mp4"))


if __name__ == "__main__":
    unittest.main()
