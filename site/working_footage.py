"""Index original working recordings from the project's isolated desktop fixtures."""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import re
import subprocess

from dispatch_trials import DESKTOP, PUBLIC, digest, read, write_or_check

TARGET = DESKTOP / "working-footage"
EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v", ".gif"}
FAMILIES = {
    "arrival-watch": "Dinosaur timing",
    "dispatch-workflow": "Dispatch desk",
    "display-wait": "Display timing",
    "document-relay": "Document lookup",
    "foreground-change": "Foreground changes",
    "moving-drop": "Moving drop target",
    "native-document-scroll": "Document scrolling",
    "native-file-drop": "File manager",
    "opacity-boundary": "Opacity changes",
    "optical-hold": "Display holds",
    "output-lines": "Output lines",
    "overview-diagnostic": "Parcel desk overview",
    "owner-action-context": "Menu at pointer arrival",
    "owner-word-probe": "Parcel desk labels",
    "parcel-intake": "Parcel intake",
    "parcel-word-diagnostic": "Parcel label check",
    "parcel-word-plan": "Parcel sorting",
    "signal-dispatch": "Dispatch signals",
    "submitted-surface": "Submitted surfaces",
}
STAMP = re.compile(r"(\d{8}T\d{6})(?:\d*)Z")


def collect_working(project, check):
    project = project.resolve()
    catalog_path = TARGET / "catalog.json"
    pins_path = DESKTOP / "archive-recordings.json"
    pins = read(pins_path)
    prefix = TARGET.name + "/"
    prior = {pin["sha256"]: (name, pin) for name, pin in pins.items() if name.startswith(prefix)}
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=PUBLIC).decode().rstrip("\0").split("\0")
    elsewhere = {digest(PUBLIC / path) for path in tracked if Path(path).suffix.lower() in EXTENSIONS
                 and not (PUBLIC / path).is_relative_to(TARGET)}
    # Candidates from the documented archive may have been recorded by the preceding importer on this run.
    elsewhere.update(pin["sha256"] for name, pin in pins.items() if not name.startswith(prefix))
    sources = defaultdict(list)
    artifacts = project / "artifacts"
    dirs = [artifacts / name for name in FAMILIES]
    dirs += sorted(artifacts.glob("*-first-attempt"))
    for directory in dirs:
        for path in sorted(directory.rglob("*")):
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                assert path.resolve().is_relative_to(artifacts)
                source_hash = digest(path)
                if source_hash not in elsewhere or source_hash in prior:
                    sources[source_hash].append(path.relative_to(project))
    dashboard = read(project / "demos/dashboard/recordings.json")
    for name in sorted(dashboard):
        relative = Path(name)
        if relative.parent == Path("demos/recorded-desktop") and relative.suffix.lower() in EXTENSIONS:
            assert (project / relative).resolve().is_relative_to(project / "demos/recorded-desktop")
            identity = digest(project / relative)
            if identity not in elsewhere or identity in prior:
                sources[identity].append(relative)
    if set(prior) - sources.keys():
        raise ValueError("Previously indexed working footage is missing from the source archive")
    items = []
    for fingerprint, files in sorted(sources.items()):
        if fingerprint in prior:
            key, original = prior[fingerprint]
            source = Path(original["source"])
            assert source in files
        else:
            source = min(files, key=lambda p: (p.name == "capture.partial.mp4",
                         not bool(STAMP.search(p.as_posix())), p.name == "first-batch.mp4", p))
            group = source.parts[1]
            key = f"{prefix}{group}/{fingerprint[:20]}{source.suffix.lower()}"
            assert key not in pins
            pins[key] = dict(source=source.as_posix(), sha256=fingerprint)
        group = source.parts[1]
        label = FAMILIES.get(group, group.replace("-", " ").capitalize())
        match = STAMP.search(source.as_posix())
        if match:
            when = datetime.strptime(match[1], "%Y%m%dT%H%M%S").strftime("%Y-%m-%d %H:%M:%S UTC")
        else:
            when = "replay " + re.sub("^dispatch-", "", source.stem)[:12]
        title = f"{label} · {when}"
        if source.as_posix() in dashboard:
            title = dashboard[source.as_posix()]["title"]
        partial = all(p.name == "capture.partial.mp4" for p in files)
        if partial:
            title += " · partial recording"
        public = (DESKTOP / key).relative_to(PUBLIC).as_posix()
        items.append(dict(recording=public, title=title, group=label, sha256=fingerprint,
                          sources=sorted(p.as_posix() for p in files), marked_partial=partial))
    repeated = Counter(item["title"] for item in items)
    for item in items:
        if repeated[item["title"]] > 1:
            item["title"] += " · " + item["sha256"][:8]
    items.sort(key=lambda item: (item["group"], item["title"], item["recording"]))
    TARGET.mkdir(exist_ok=True)
    write_or_check(catalog_path, items, check)
    write_or_check(pins_path, pins, check)
    print(f"{len(items)} working recordings")
