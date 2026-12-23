import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import GH, MD, check_document_links, collect_media, featured_recording, relative, render_entries, render_site, replay_id, selected_notebook
from check import Document


class RecordingLinks(unittest.TestCase):
    def test_selected_notebook_survives_a_new_evidence_release(self):
        url = f"{GH}/releases/download/player/sdcp-contest.ipynb"
        readme = f"[Download the selected contest notebook]({url})"
        asset = dict(name="sdcp-contest.ipynb", browser_download_url=url, digest="sha256:" + "a"*64)
        player = dict(tag_name="player", draft=False, prerelease=False, assets=[asset])
        evidence = dict(tag_name="cameras", draft=False, prerelease=False, assets=[])
        self.assertEqual(selected_notebook(readme, [evidence, player]),
                         dict(url=url, release="player", sha256="a"*64))
        with self.assertRaisesRegex(ValueError, "missing"):
            selected_notebook(readme, [evidence])

    def test_duplicate_release_replay_bookmarks_survive_republication(self):
        from unittest.mock import patch

        releases = []
        for tag in ("first", "second"):
            url = f"{GH}/releases/download/{tag}/game.mp4"
            releases.append(dict(draft=False, name=tag, assets=[
                dict(id=len(releases) + 1, name="game.mp4", browser_download_url=url, digest="sha256:" + "1" * 64)
            ]))
        first = replay_id(releases[0]["assets"][0]["browser_download_url"])
        second = replay_id(releases[1]["assets"][0]["browser_download_url"])
        for tracked, ordering in (([], releases[::-1]), ([], releases), (["media/game.mp4"], releases)):
            with self.subTest(tracked=tracked, order=ordering[0]["name"]), patch("build.checksum", return_value="1" * 64):
                (film,), _ = collect_media(tracked, ordering)
                self.assertTrue({first, second} <= {film["id"], *film.get("aliases", [])})
                film.update(kind="Video", duration=9.6)
                with TemporaryDirectory() as out:
                    doc = Path(out) / "README.md"
                    doc.write_text(f"[Goal](https://lucronn.github.io/sdcp/#{first}?t=9.5)")
                    self.assertEqual(check_document_links([doc], [], [film]), 1)

    def test_repository_bookmarks_follow_existing_milestones_and_playable_chapters(self):
        base = "https://lucronn.github.io/sdcp/#"
        entries = [dict(id="milestone-paid", recordings=["replay-mine"])]
        videos = [dict(id="replay-mine", entries=["milestone-paid"], kind="Video", duration=10.4)]
        with TemporaryDirectory() as tmp:
            page = Path(tmp) / "README.md"
            page.write_text(f"[Game]({base}milestone-paid) · [Payment]({base}replay-mine?t=10.3) · "
                            f"[Latest]({base}latest-replay) · `[example]({base}replay-missing)`")
            self.assertEqual(check_document_links([page], entries, videos), 3)
            for fragment in ("milestone-gone", "replay-gone", "replay-mine?t=10.4", "milestone-paid?t=2"):
                with self.subTest(fragment=fragment):
                    page.write_text(f"[Result]({base}{fragment})")
                    with self.assertRaisesRegex(ValueError, "README.md"):
                        check_document_links([page], entries, videos)

    def test_latest_replay_when_a_milestone_reuses_earlier_footage(self):
        entries = [
            {"id": "text-only", "recordings": []},
            {"id": "fresh-races", "recordings": ["baseline", "course-b", "course-a"]},
            {"id": "earlier-race", "recordings": ["baseline"]},
        ]
        records = {
            "baseline": {"entries": ["fresh-races", "earlier-race"]},
            "course-a": {"entries": ["fresh-races"]},
            "course-b": {"entries": ["fresh-races"]},
        }
        self.assertIs(featured_recording(entries, records), records["course-b"])
        entries[1]["recordings"] = ["baseline"]
        self.assertIs(featured_recording(entries, records), records["baseline"])
        self.assertIs(featured_recording(entries[:1], records), records["baseline"])
        self.assertIsNone(featured_recording(entries[:1], {}))

    def test_recording_start_time_survives_relative_and_release_links(self):
        path = "media/run.mp4"
        release = GH + "/releases/download/v1/run.mp4"
        film = dict(id="replay-run", entries=[], kind="Video", duration=9.6)
        aliases = {path: film, release: film}
        def render(links):
            entry = dict(id="milestone-test", title="Test", recordings=[], directories=[],
                         tokens=MD.parse(" ".join(f"[Watch]({url})" for url in links)))
            with TemporaryDirectory() as out:
                render_entries([entry], {path}, aliases, "1234", Path(out))
            return entry
        result = render([path, path + "#t=0.4", release + "#t=9.5"])
        self.assertEqual(result["recordings"], ["replay-run"])
        self.assertIn('href="#replay-run?t=0.4"', result["html"])
        self.assertIn('href="#replay-run?t=9.5"', result["html"])
        for fragment in ("#t=-2", "#t=9.6", "#t=soon"):
            with self.subTest(fragment=fragment), self.assertRaisesRegex(ValueError, "Invalid video start"):
                render([path + fragment])

    def test_the_page_carries_its_own_downloadable_catalog(self):
        title = "Two <printed> rows & a café price"
        entry = dict(id="milestone-two-rows", title=title, recordings=["replay-rows"], html="")
        film = dict(id="replay-rows", title=title, key="rows.mp4", kind="Video", seconds=10,
                    entries=[entry["id"]], poster="rows.jpg", url="rows.mp4", original="rows.mp4")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            notebook = dict(url=f"{GH}/releases/download/player/sdcp-contest.ipynb", sha256="a"*64, release="player")
            render_site(root, [entry], [film], [], [], "abc123", notebook=notebook, demos={film["key"]: "Watch the demo"})
            page = Document()
            page.feed((root / "index.html").read_text())
            exported = json.loads((root / "catalog.json").read_text())
            self.assertNotIn("<", page.catalog_json)
            self.assertEqual(json.loads(page.catalog_json), exported)
            self.assertIn(("href", exported["contest_notebook"]["url"]), page.links)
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
