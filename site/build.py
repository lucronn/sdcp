"""Build the public progress tracker from the journal, tracked recordings and GitHub."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import hashlib
import json
import posixpath
import re
import shutil
import subprocess
import unicodedata
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt

import preview_cache
from prepare_road_test import publish_held_out

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
REPO = "lucronn/sdcp"
GH = "https://github.com/" + REPO
VIDEO = {".mp4", ".webm", ".mov", ".m4v", ".gif"}
SELECTED_DEMOS = {
    "media/practice-demos/appearance-choice/two-editor-routes.mp4": "The same four moves with half the round trips",
    "media/same-model-race.mp4": "The same GPT drives from two kinds of input",
    "media/practice-demos/learned-color-ranges/pictures-to-lanes.mp4": "What the frog sees in a game picture",
    "benchmarks/four-games/released-notebook/four-games.mp4": "One notebook plays four contest games",
}
MD = MarkdownIt("commonmark", {"html": False}).enable("table")


def cmd(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True)


def api(name, endpoint, metadata):
    pages = (
        json.loads((metadata / (name + ".json")).read_text())
        if metadata
        else json.loads(
            cmd("gh", "api", "--paginate", "--slurp", "repos/" + REPO + "/" + endpoint)
        )
    )
    return [item for page in pages for item in page]


def slug(title):
    normalized = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")


def journal():
    tokens = MD.parse((ROOT / "PROGRESS.md").read_text())
    starts = [
        i
        for i, token in enumerate(tokens)
        if token.type == "heading_open" and token.tag == "h2"
    ]
    if not starts:
        raise ValueError("The progress log contains no milestones")
    items, ids = [], set()
    for i, end in zip(starts, starts[1:] + [len(tokens)]):
        title = tokens[i + 1].content
        base = "milestone-" + slug(title)
        key, n = base, 1
        while key in ids:
            n += 1
            key = f"{base}-{n}"
        ids.add(key)
        items.append(
            {
                "title": title,
                "id": key,
                "tokens": tokens[i + 3 : end],
                "recordings": [],
                "directories": [],
            }
        )
    return items


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def replay_id(key):
    return "replay-" + hashlib.sha256(key.encode()).hexdigest()[:16]


def selected_notebook(readme, releases):
    links = re.findall(r"\[Download the selected contest notebook\]\(([^\s)]+)\)", readme)
    if len(links) != 1:
        raise ValueError("The README must identify one selected contest notebook")
    for release in releases:
        if release["draft"] or release["prerelease"]:
            continue
        for asset in release["assets"]:
            if asset["name"] == "sdcp-contest.ipynb" and asset["browser_download_url"] == links[0]:
                digest = asset.get("digest") or ""
                if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
                    raise ValueError("The selected notebook has no published SHA-256")
                return {"url": links[0], "release": release["tag_name"], "sha256": digest[7:]}
    raise ValueError(f"The README notebook download is missing from published releases: {links[0]}")


def collect_media(tracked, releases):
    media, aliases, by_hash = [], {}, {}
    for path in sorted(tracked):
        if Path(path).suffix.lower() not in VIDEO:
            continue
        record = {
            "key": path,
            "file": ROOT / path,
            "name": Path(path).name,
            "original": None,
            "sha256": checksum(ROOT / path),
            "entries": [],
        }
        media.append(record)
        aliases[path] = record
        by_hash.setdefault(record["sha256"], record)
    for release in releases:
        if release["draft"]:
            continue
        for asset in release["assets"]:
            if Path(asset["name"]).suffix.lower() not in VIDEO:
                continue
            url = asset["browser_download_url"]
            raw_hash = (asset.get("digest") or "").removeprefix("sha256:")
            record = by_hash.get(raw_hash)
            if record is None:
                record = {
                    "key": url,
                    "file": None,
                    "name": asset["name"],
                    "original": url,
                    "entries": [],
                    "asset": asset["id"],
                    "sha256": raw_hash,
                    "release": release["name"] or release["tag_name"],
                }
                media.append(record)
                if raw_hash:
                    by_hash[raw_hash] = record
            aliases[url] = record
    for item in media:
        item["id"] = replay_id(item["key"])
    for key, item in aliases.items():
        if key != item["key"]:
            item.setdefault("aliases", []).append(replay_id(key))
    return media, aliases


def relative(url):
    parts = urlsplit(url)
    if not parts.scheme and not parts.netloc and parts.path:
        return posixpath.normpath(unquote(parts.path))
    for start in (
        GH + "/blob/refs/heads/main/",
        GH + "/blob/main/",
        GH + "/raw/refs/heads/main/",
        GH + "/raw/main/",
        "https://raw.githubusercontent.com/" + REPO + "/refs/heads/main/",
        "https://raw.githubusercontent.com/" + REPO + "/main/",
    ):
        if url.startswith(start):
            return unquote(urlsplit(url[len(start) :]).path)
    return None


def render_entries(entries, tracked, aliases, commit, out):
    directories = {str(p) for name in tracked for p in Path(name).parents}
    directories.discard(".")
    journal_anchors = {
        "#" + item["id"].removeprefix("milestone-"): "#" + item["id"]
        for item in entries
    }
    for entry in entries:
        for block in entry["tokens"]:
            for token in block.children or []:
                if token.type not in ("image", "link_open"):
                    continue
                image = token.type == "image"
                attr = "src" if image else "href"
                url = token.attrGet(attr)
                if not image and url in journal_anchors:
                    token.attrSet("href", journal_anchors[url])
                    continue
                path = relative(url)
                record = aliases.get(url) or aliases.get(path)
                if not record and url.startswith(GH + "/releases/download/"):
                    asset_url = urlsplit(url)
                    if Path(unquote(asset_url.path)).suffix.lower() in VIDEO:
                        canonical = asset_url._replace(query="", fragment="").geturl()
                        record = aliases.get(canonical)
                        if not record:
                            raise ValueError(
                                f"Missing release recording in {entry['title']}: {url}"
                            )
                if record:
                    if entry["id"] not in record["entries"]:
                        record["entries"].append(entry["id"])
                        entry["recordings"].append(record["id"])
                    if image:
                        token.attrSet("src", record["poster"])
                    else:
                        href = "#" + record["id"]
                        fragment = urlsplit(url).fragment
                        if fragment.startswith("t="):
                            cue = re.fullmatch(r"t=([0-9]+(?:\.[0-9]+)?)", fragment)
                            if not cue or record["kind"] != "Video" or float(cue[1]) >= record["duration"]:
                                raise ValueError(f"Invalid video start time in {entry['title']}: {url}")
                            href += "?" + fragment
                        token.attrSet("href", href)
                        token.attrSet("data-play", record["id"])
                    continue
                if path is None:
                    continue
                if path not in tracked and path not in directories:
                    raise ValueError(
                        f"Missing journal evidence in {entry['title']}: {url}"
                    )
                if image:
                    dest = (
                        "pictures/"
                        + hashlib.sha256(path.encode()).hexdigest()[:16]
                        + Path(path).suffix
                    )
                    if (ROOT / path).is_file():
                        shutil.copyfile(ROOT / path, out / dest)
                    else:
                        with (out / dest).open("wb") as target:
                            subprocess.run(
                                ["git", "show", f"{commit}:{path}"],
                                cwd=ROOT,
                                stdout=target,
                                check=True,
                            )
                    token.attrSet("src", dest)
                    token.attrSet("loading", "lazy")
                else:
                    directory = path in directories
                    if directory:
                        entry["directories"].append(path)
                    target = (
                        f"{GH}/{'tree' if directory else 'blob'}/{commit}/{quote(path)}"
                    )
                    frag = urlsplit(url).fragment
                    token.attrSet("href", target + ("#" + frag if frag else ""))
        entry["html"] = MD.renderer.render(entry.pop("tokens"), MD.options, {})


def describe_recording(record, url, poster, seconds):
    record.update(
        url=url, poster=poster, duration=seconds, seconds=round(seconds),
        kind="GIF" if Path(record["name"]).suffix.lower() == ".gif" else "Video",
    )


def materialize(record, out, previews=None):
    suffix = Path(record["name"]).suffix.lower()
    media = out / "recordings" / (record["id"] + suffix)
    poster = out / "posters" / (record["id"] + ".jpg")
    entry = None
    if record["file"] is None:
        with media.open("wb") as dest:
            subprocess.run(
                [
                    "gh",
                    "api",
                    "-H",
                    "Accept: application/octet-stream",
                    f"repos/{REPO}/releases/assets/{record['asset']}",
                ],
                stdout=dest,
                check=True,
            )
        if record["sha256"] and checksum(media) != record["sha256"]:
            raise ValueError(f"Release checksum failed for {record['key']}")
    else:
        shutil.copyfile(record["file"], media)
        if previews is not None:
            if checksum(media) != record["sha256"]:
                raise ValueError(f"Recording changed during the build: {record['key']}")
            entry = previews / (record["sha256"] + suffix + ".preview")
            seconds = preview_cache.restore(entry, poster)
            if seconds is not None:
                describe_recording(record, media.relative_to(out).as_posix(), poster.relative_to(out).as_posix(), seconds)
                return True
    info = json.loads(
        cmd(
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name:format=duration",
            "-of",
            "json",
            str(media),
        )
    )
    seconds = float(info["format"]["duration"])
    if seconds <= 0 or not info["streams"]:
        raise ValueError(f"Empty recording: {record['key']}")
    if suffix != ".gif" and (
        info["streams"][0]["codec_name"] not in {"h264", "vp8", "vp9", "av1"}
        or suffix in {".mov", ".m4v"}
    ):
        playable = media.with_name(record["id"] + "-browser.mp4")
        cmd(
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "1",
            "-i",
            str(media),
            "-vf",
            "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            "-threads",
            "1",
            str(playable),
        )
        media.unlink()
        media = playable
        entry = None
    cmd(
        "ffmpeg",
        "-loglevel",
        "error",
        "-threads",
        "1",
        "-ss",
        str(min(1, seconds / 4)),
        "-i",
        str(media),
        "-frames:v",
        "1",
        "-filter_threads",
        "1",
        "-vf",
        "scale='min(640,iw)':-2",
        "-q:v",
        "4",
        "-threads",
        "1",
        str(poster),
    )
    if not poster.is_file() or not poster.stat().st_size:
        raise ValueError(f"Missing poster for {record['key']}")
    # A compatible release asset already has a stable URL with byte-range support.
    # Keep the checked local copy only when the browser needs a converted version.
    url = media.relative_to(out).as_posix()
    if record["file"] is None and media.name == record["id"] + suffix:
        url = record["original"]
        media.unlink()
    if entry is not None:
        preview_cache.save(entry, seconds, poster)
    describe_recording(record, url, poster.relative_to(out).as_posix(), seconds)
    return False


def label_recordings(media, entries, commit):
    by_id = {e["id"]: e for e in entries}
    for record in media:
        path = Path(record["key"])
        if not record["entries"] and record["file"]:
            matches = [
                (len(p), e)
                for e in entries
                for p in e["directories"]
                if p in {str(x) for x in path.parents}
            ]
            if matches:
                _, entry = max(matches, key=lambda item: item[0])
                record["entries"].append(entry["id"])
                entry["recordings"].append(record["id"])
        human = path.stem.replace("-", " ").replace("_", " ").capitalize()
        entry = by_id[record["entries"][0]] if record["entries"] else None
        if entry:
            title = entry["title"]
            if len(entry["recordings"]) > 1:
                title += " / " + (
                    human if human != "Replay" else path.parent.name.replace("-", " ")
                )
        elif record["file"]:
            readme = record["file"].parent / "README.md"
            heading = (
                re.search(r"^# (.+)$", readme.read_text(), re.MULTILINE)
                if readme.is_file()
                else None
            )
            title = heading[1] if heading and human == "Replay" else human
            if title == "Replay":
                title = path.parent.name.replace("-", " ").capitalize()
        else:
            title = record["release"] + " / " + human
        record["title"] = title
        record["original"] = (
            record["original"] or f"{GH}/blob/{commit}/{quote(record['key'])}"
        )
    archive = "benchmarks/desktop-demos/dispatch-archive/"
    trials = json.loads((ROOT / archive / "trials.json").read_bytes())["recordings"]
    archived_titles = {trial["recording"]: trial["title"] for trial in trials}
    for record in media:
        if record["key"].startswith(archive):
            record["title"] = archived_titles[record["key"]]
    working = "benchmarks/desktop-demos/working-footage/"
    footage = json.loads((ROOT / working / "catalog.json").read_bytes())
    working_titles = {row["recording"]: row["title"] for row in footage}
    for record in media:
        if record["key"].startswith(working):
            record["working"] = True
            record["title"] = working_titles[record["key"]]
    position = {e["id"]: i for i, e in enumerate(entries)}
    media.sort(
        key=lambda r: (
            min((position[i] for i in r["entries"]), default=len(entries)),
            r["title"],
            r["key"],
        )
    )


def tstamp(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}"


def featured_recording(entries, records):
    for entry in entries:
        if entry["recordings"]:
            candidates = [records[key] for key in entry["recordings"]]
            for recording in candidates:
                if recording["entries"] == [entry["id"]]:
                    return recording
            return candidates[0]
    return next(iter(records.values()), None)


def check_document_links(paths, entries, media):
    """Resolve the tracker addresses readers can follow from repository Markdown."""
    records = {item["id"]: item for item in media}
    records.update((alias, item) for item in media for alias in item.get("aliases", []))
    anchors = set(records) | {entry["id"] for entry in entries}
    template = (SITE / "index.template.html").read_text()
    anchors.update(re.findall(r'\bid="([\w-]+)"', template))
    anchors.update(("latest", "latest-replay", "working-footage", "milestone-recordings"))
    feature = featured_recording(entries, records)
    count = 0
    for path in paths:
        source = path.read_text()
        if "lucronn.github.io/sdcp" not in source.lower():
            continue
        for block in MD.parse(source):
            for token in block.children or []:
                if token.type != "link_open":
                    continue
                url = token.attrGet("href")
                target = urlsplit(url)
                if (target.hostname != "lucronn.github.io" or target.path.rstrip("/") != "/sdcp"
                        or not target.fragment):
                    continue
                key, has_query, query = target.fragment.partition("?")
                if key not in anchors:
                    raise ValueError(f"Missing tracker destination in {path}: {url}")
                if has_query:
                    record = feature if key == "latest-replay" else records.get(key)
                    cue = re.fullmatch(r"t=([0-9]+(?:\.[0-9]+)?)", query)
                    if not cue or not record or record["kind"] != "Video" or float(cue[1]) >= record["duration"]:
                        raise ValueError(f"Invalid tracker chapter in {path}: {url}")
                count += 1
    return count


def render_site(out, entries, media, milestones, issues, commit, *, notebook, demos=SELECTED_DEMOS):
    e = escape
    records = {m["id"]: m for m in media}
    by_path = {m["key"]: m for m in media}
    demo_links = []
    for path, label in demos.items():
        film = by_path.get(path)
        if not film or not film["entries"]:
            raise ValueError(f"Selected demo needs a recording and a milestone: {path}")
        demo_links.append(
            f'<a href="#{film["id"]}" data-play="{film["id"]}">'
            f'<img src="{e(film["poster"])}" alt="" width="96" height="54">'
            f'<span><b>{e(label)}</b><small>{tstamp(film["seconds"])}</small></span></a>'
        )
    details = []
    for entry in entries:
        n = len(entry["recordings"])
        label = (
            f'<span class="has-replay">{n} replay{"s" if n != 1 else ""}</span>'
            if n
            else ""
        )
        links = "".join(
            f'<a data-play="{mid}" href="{records[mid]["url"]}">Play {e(records[mid]["title"])}</a>'
            for mid in entry["recordings"]
        )
        if n > 25:
            links = (f'<details class="all-recordings"><summary>Browse all {n} recordings</summary>'
                     f'<div class="entry-links">{links}</div></details>')
        details.append(
            f'<details class="milestone" data-item id="{entry["id"]}"><summary>'
            f'<span>{e(entry["title"])}</span>{label}<i aria-hidden="true"></i></summary>'
            f'<div class="entry-body">{entry["html"]}<div class="entry-links">{links}'
            f'<a href="#{entry["id"]}">Permalink</a></div></div></details>'
        )
    cards = []
    for m in media:
        cards.append(
            f'<article class="film" data-item id="{m["id"]}"><a class="film-link" data-play="{m["id"]}" '
            f'href="{m["url"]}"><div class="still"><img loading="lazy" src="{m["poster"]}" alt="">'
            f'<span class="duration">{m["kind"]} / {tstamp(m["seconds"])}</span></div>'
            f"<h3>{e(m['title'])}</h3></a></article>"
        )
    work = []
    for m in milestones:
        done, opened = m["closed_issues"], m["open_issues"]
        work.append(
            f'<article data-item class="work-item"><p>GitHub milestone · {e(m["state"])}</p>'
            f'<h3><a href="{e(m["html_url"])}">{e(m["title"])}</a></h3>'
            f'<progress value="{done}" max="{max(1, done + opened)}" aria-label="Closed issues"></progress>'
            f"<small>{done} of {done + opened} issues closed</small></article>"
        )
    for issue in issues:
        work.append(
            f'<article data-item class="issue"><a href="{e(issue["html_url"])}">'
            f"<span>#{issue['number']}</span>{e(issue['title'])}</a></article>"
        )
    feature = featured_recording(entries, records)
    feature_markup = ""
    if feature:
        feature_markup = (
            f'<a class="featured" data-play="{feature["id"]}" href="{feature["url"]}">'
            f'<img src="{feature["poster"]}" fetchpriority="high" alt="{e(feature["title"])}">'
            f'<span class="feature-caption"><b>▶ &nbsp; Watch replay</b><span>{tstamp(feature["seconds"])}</span></span></a>'
        )
    catalog = {
        "commit": commit,
        "contest_notebook": notebook,
        "milestones": [
            {k: v for k, v in item.items() if k in {"title", "id", "recordings"}}
            for item in entries
        ],
        "recordings": [
            {
                k: v
                for k, v in item.items()
                if k
                in {
                    "key",
                    "id",
                    "aliases",
                    "title",
                    "url",
                    "poster",
                    "kind",
                    "seconds",
                    "entries",
                    "original",
                    "working",
                }
            }
            for item in media
        ],
        "github_milestones": [m["number"] for m in milestones],
        "open_issues": [i["number"] for i in issues],
    }
    # JSON stays inert in the HTML script element even when a title contains markup.
    data = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (out / "catalog.json").write_text(data)
    index = Template((SITE / "index.template.html").read_text()).substitute(
        feature=feature_markup,
        notebook_url=e(notebook["url"]),
        demos="".join(demo_links),
        latest_id=entries[0]["id"],
        latest=e(entries[0]["title"]),
        milestones="".join(details),
        videos="".join(cards),
        work="".join(work),
        n_milestones=len(entries),
        n_videos=len(media),
        n_working=sum(bool(record.get("working")) for record in media),
        n_work_items=len(work),
        refreshed=datetime.now(UTC).strftime("%d %b %Y"),
        sha=commit[:7],
        commit=commit,
        catalog=data,
    )
    (out / "index.html").write_text(index)


def build(out, metadata, preview_directory=None):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Build into an empty directory")
    for name in ("recordings", "posters", "pictures"):
        (out / name).mkdir()
    for name in ("style.css", "tracker.js"):
        shutil.copyfile(SITE / name, out / name)
    shutil.copytree(SITE / "fonts", out / "fonts")
    shutil.copytree(SITE / "road-test", out / "road-test")
    publish_held_out(out / "road-test")
    shutil.copytree(SITE / "editor-test", out / "editor-test")
    shutil.copytree(SITE / "word-history", out / "word-history")
    shutil.copytree(SITE / "change-history", out / "change-history")
    shutil.copytree(SITE / "pad-reader", out / "pad-reader")
    shutil.copytree(SITE / "appearance-choice", out / "appearance-choice")
    shutil.copytree(SITE / "camera-replay", out / "camera-replay")
    tracked = set(cmd("git", "ls-files", "-z").rstrip("\0").split("\0"))
    commit = cmd("git", "rev-parse", "HEAD").strip()
    entries = journal()
    releases = api("releases", "releases?per_page=100", metadata)
    for release in releases:
        if release["draft"]:
            continue
        number = release["id"]
        name = f"assets-{number}"
        if metadata is None or (metadata / (name + ".json")).exists():
            release["assets"] = api(name, f"releases/{number}/assets?per_page=100", metadata)
    notebook = selected_notebook((ROOT / "README.md").read_text(), releases)
    milestones = api("milestones", "milestones?state=all&per_page=100", metadata)
    issues = [
        i
        for i in api("issues", "issues?state=open&per_page=100", metadata)
        if "pull_request" not in i
    ]
    media, aliases = collect_media(tracked, releases)
    local = [record for record in media if record["file"]]
    previews = None
    if preview_directory is not None:
        previews = preview_directory / preview_cache.recipe()
        previews.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        reused = sum(pool.map(lambda record: materialize(record, out, previews), local))
    if previews is not None:
        print(f"Reused {reused} of {len(local)} local recording previews.", flush=True)
    for record in media:
        if not record["file"]:
            materialize(record, out)
    render_entries(entries, tracked, aliases, commit, out)
    label_recordings(media, entries, commit)
    documents = [ROOT / path for path in sorted(tracked) if path.lower().endswith(".md")]
    bookmarks = check_document_links(documents, entries, media)
    print(f"Verified {bookmarks} tracker links across {len(documents)} repository Markdown files.", flush=True)
    render_site(out, entries, media, milestones, issues, commit, notebook=notebook)
    (out / ".nojekyll").touch()
    print(
        f"{len(entries)} journal entries, {len(media)} recordings, {len(milestones)} GitHub milestones, {len(issues)} open issues"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--metadata",
        type=Path,
        help="Directory of paginated GitHub API snapshots for an offline index",
    )
    parser.add_argument("--preview-cache", type=Path, help="Reuse verified local poster images and measured durations")
    args = parser.parse_args()
    build(args.output.resolve(), args.metadata, args.preview_cache)
