"""Fail the Pages build if an entry, playable file, poster, link target or issue is lost."""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build import GH, ROOT, VIDEO, checksum, cmd, journal


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.featured = []
        self.work_tab = None
        self.in_catalog = False
        self.catalog_json = ""

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "script" and attrs.get("id") == "progress-catalog":
            assert attrs.get("type") == "application/json"
            self.in_catalog = True
        if tag == "a" and attrs.get("data-section") == "open-work":
            self.work_tab = ""
        if tag == "a" and "featured" in attrs.get("class", "").split():
            self.featured.append(attrs.get("data-play"))
        if "id" in attrs:
            key = attrs["id"]
            if key in self.ids:
                raise ValueError(f"Duplicate element ID {key}")
            self.ids.add(key)
        for attr in ("src", "href", "data-play"):
            if attr in attrs:
                self.links.append((attr, attrs[attr]))

    def handle_data(self, data):
        if self.in_catalog:
            self.catalog_json += data
        if self.work_tab is not None:
            self.work_tab += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_catalog = False
        if tag == "a" and self.work_tab is not None:
            self.work_label = self.work_tab.strip()
            self.work_tab = None


def check_desktop_archive(checkout, tracked):
    directory = Path("benchmarks/desktop-demos")
    manifest = json.loads((checkout / directory / "archive-recordings.json").read_bytes())
    for name, original in manifest.items():
        path = directory / name
        if path.as_posix() not in tracked:
            raise ValueError(f"Archived recording missing from the tracker: {path}")
        if checksum(checkout / path) != original["sha256"]:
            raise ValueError(f"Archived recording differs from its source: {path}")

    from dispatch_trials import recording_index
    study = checkout / directory / "dispatch-archive"
    archive = json.loads((study / "trials.json").read_bytes())
    films = archive["recordings"]
    assert len({row["sha256"] for row in films}) == len(films)
    assert (study / "RECORDINGS.md").read_text() == recording_index(films)
    example = study / "six-lookups.json"
    assert checksum(example) in archive["measurements"].values()
    for row in films:
        clip = row["recording"]
        assert clip in tracked and checksum(checkout / clip) == row["sha256"], clip
        assert row["measurements"] and set(row["measurements"]) <= archive["measurements"].keys()
    cohort = json.loads(example.read_bytes())
    assert cohort["enrolled"] == len(cohort["runs"])
    assert cohort["passed"] == sum(case["passed"] for case in cohort["runs"])
    for case in cohort["runs"]:
        matches = [row for row in films if case["run"] in {str(Path(s).parent) for s in row["sources"]}]
        if case.get("replay_sha256"):
            matches = [row for row in matches if row["sha256"] == case["replay_sha256"]]
        assert any(record.get("passed") == case["passed"] and record.get("seconds") == case["seconds"]
                   for row in matches for record in row["outcomes"])


def check_change_history(directory):
    sample = json.loads((directory / "example.json").read_bytes())
    frames = sample["frames"]
    digests = {f["image"]: checksum(directory / f["image"]) for f in frames}
    ordered = [digests[f["image"]] for f in frames]
    assert ordered[0] == ordered[-1]
    edges = [frames[i]["frame"] for i in range(1,len(frames))
             if (ordered[i-1] == ordered[0]) != (ordered[i] == ordered[0])]
    assert sample["old"] == edges[:2] and sample["new"] == edges and len(edges) == 4
    assert sample["image_bytes"] == 0 and 0 < sample["receipt_bytes"] <= 200
    for asset in ("index.html","replay.js","style.css"):
        assert (directory/asset).stat().st_size > 0


def check(root):
    from prepare_road_test import check_published
    check_published(root / 'road-test')
    check_change_history(root / 'change-history')
    pad_reader = root / "pad-reader"
    regions = json.loads((pad_reader / "regions.json").read_bytes())
    assert checksum(pad_reader / "opening.jpg") == regions["opening"]
    assert all((pad_reader / name).stat().st_size for name in ("mask.png", "inspect.js", "index.html", "style.css"))
    replay = root / 'camera-replay'
    for directory, first in ((replay, 4946), (replay / 'columns', 1), (replay / 'paddle', 1)):
        camera = json.loads((directory / 'camera.json').read_bytes())
        assert [row['frame'] for row in camera['frames']] == list(range(first, first+41))
        for i,row in enumerate(camera['frames']):
            update = directory / 'updates' / f"{row['frame']}.bin"
            if row.get('repeat_previous'):
                assert i and row['jpeg'] == camera['frames'][i-1]['jpeg'] and row['bytes'] == 0 and not update.exists()
            else:
                assert update.stat().st_size == row['bytes'] and checksum(update) == row['wire_sha256'], update
        assert sum(row['bytes'] for row in camera['frames']) == camera['update_bytes']
    history = root / 'word-history'
    readings = json.loads((history / 'readings.json').read_bytes())['cases']
    assert len(readings) == 8 and all(row['same_end_pixels'] for row in readings)
    for row in readings:
        pictures = {*row['endpoint_images'], *(f['image'] for f in row['sequence'])}
        assert all(checksum(history / 'frames' / (key + '.png')) == key for key in pictures)
    edits = json.loads((root / 'editor-test/cases.json').read_bytes())
    assert [row['id'] for row in edits] == list(range(1,25))
    assert [sum(row[method]['found'] for row in edits) for method in ('full','sdcp')] == [4,18]
    for row in edits:
        for kind in ('before','after','read'):
            picture = root / 'editor-test/images' / f"{row['id']}-{kind}.png"
            assert checksum(picture) == row['image_sha256'][kind], picture
    catalog = json.loads((root / "catalog.json").read_bytes())
    document = Document()
    document.feed((root / "index.html").read_text())
    assert json.loads(document.catalog_json) == catalog, "The journal and standalone catalogs differ"
    assert ("href", catalog["contest_notebook"]["url"]) in document.links
    entries, films = catalog["milestones"], catalog["recordings"]
    work_count = len(catalog["open_issues"]) + len(catalog["github_milestones"])
    assert document.work_label == f"GitHub work {work_count}"
    assert [(e["id"], e["title"]) for e in entries] == [
        (e["id"], e["title"]) for e in journal()
    ]
    film_ids, entry_ids = {f["id"] for f in films}, {e["id"] for e in entries}
    assert film_ids | entry_ids <= document.ids
    assert len(films) == len(film_ids)
    aliases = [alias for film in films for alias in film.get("aliases", [])]
    assert len(aliases) == len(set(aliases)) and film_ids.isdisjoint(aliases)
    with_footage = [entry["recordings"] for entry in entries if entry["recordings"]]
    expected_feature = [film["id"] for film in films[:1]]
    if with_footage:
        latest, *older = with_footage
        older_recordings = {key for recordings in older for key in recordings}
        new = [key for key in latest if key not in older_recordings]
        expected_feature = (new or latest)[:1]
    assert document.featured == expected_feature
    tracked = {
        p
        for p in cmd("git", "ls-files", "-z").rstrip("\0").split("\0")
        if Path(p).suffix.lower() in VIDEO
    }
    assert tracked == {f["key"] for f in films if not f["key"].startswith("https://")}
    check_desktop_archive(ROOT, tracked)
    working_root = Path("benchmarks/desktop-demos/working-footage")
    working = json.loads((ROOT / working_root / "catalog.json").read_bytes())
    expected = {r["recording"]: r for r in working}
    assert len(expected) == len({r["sha256"] for r in working}) == len(working)
    published = {r["key"]: r for r in films if r.get("working")}
    assert published.keys() == expected.keys()
    assert all(published[k]["title"] == v["title"] for k, v in expected.items())
    for record in films:
        if urlsplit(record["url"]).scheme:
            assert record["url"] == record["key"] == record["original"]
            assert record["url"].startswith(GH + "/releases/download/")
        else:
            assert (root / record["url"]).stat().st_size > 0
        assert (root / record["poster"]).stat().st_size > 0
        assert set(record["entries"]) <= entry_ids
    for entry in entries:
        assert set(entry["recordings"]) <= film_ids
    urls = {v for attr, v in document.links if attr == "href"}
    for number in catalog["open_issues"]:
        assert f"https://github.com/lucronn/sdcp/issues/{number}" in urls
    for number in catalog["github_milestones"]:
        assert f"https://github.com/lucronn/sdcp/milestone/{number}" in urls
    for attr, link in document.links:
        if attr == "data-play":
            assert link in film_ids, link
        else:
            target = urlsplit(link)
            if target.scheme or target.netloc:
                continue
            if target.path:
                local = (root / unquote(target.path)).resolve()
                assert local.is_relative_to(root) and local.exists(), link
            elif target.fragment:
                anchor, separator, cue = target.fragment.partition("?")
                assert anchor in document.ids, link
                if separator:
                    assert anchor in film_ids and re.fullmatch(r"t=[0-9]+(?:\.[0-9]+)?", cue), link
    print(
        f"Verified {len(entries)} milestones, {len(films)} playable recordings and {len(document.links)} links and references"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
