from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import GH, MD, relative, render_entries


class RecordingLinks(unittest.TestCase):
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
