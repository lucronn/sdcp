"""Import desktop, practice and research recordings from the development checkout."""

import argparse
import filecmp
import hashlib
import json
import shutil
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from dispatch_trials import collect
from working_footage import collect_working

PUBLIC = Path(__file__).resolve().parents[1] / "media" / "desktop-demos"
RESEARCH = Path(__file__).resolve().parents[1] / "benchmarks" / "research-replays"
DESKTOP = RESEARCH.parent / "desktop-demos"
EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v", ".gif"}


def video_files(root):
    if not root.is_dir():
        raise FileNotFoundError(root)
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            yield path


def recordings(project):
    for directory in ("screen-to-action", "dispatch-workflow"):
        root = project / "demos" / directory
        for source in video_files(root):
            yield source, PUBLIC / directory / source.relative_to(root)
    practice = project / "artifacts" / "linkedin"
    for source in video_files(practice):
        path = source.relative_to(practice)
        if path == Path("cavebots-unreachable/the-rock-said-no.mp4"):
            yield source, PUBLIC.parent / "cavebots-next-dig.mp4"
        else:
            yield source, PUBLIC.parent / "practice-demos" / path
    for name in ("sdcp-demo.mp4", "sdcp-full-desktop.mp4", "sdcp-demo.gif"):
        yield project / "artifacts" / "demo-20261127" / name, PUBLIC / "fixture" / name
    for entry in json.loads((RESEARCH / "measurements.json").read_text()):
        study = entry["study"]
        for recording in entry["recordings"]:
            source = project / "openspec" / "changes" / study / "research" / recording
            yield source, RESEARCH / study / recording
    archive = json.loads((DESKTOP / "archive-recordings.json").read_text())
    for name, record in archive.items():
        source = project / record["source"]
        with source.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
                raise ValueError(f"Archived recording differs from its receipt: {source}")
        yield source, DESKTOP / name


def sync(project, check):
    collect(project.resolve(), check)
    collect_working(project, check)
    files = list(recordings(project))
    changes = 0
    for source, target in files:
        if not source.is_file():
            raise FileNotFoundError(source)
        if target.is_file() and filecmp.cmp(source, target, shallow=False):
            continue
        changes += 1
        print(target.relative_to(PUBLIC.parent.parent))
        if not check:
            target.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
                staged = Path(tmp.name)
            try:
                shutil.copyfile(source, staged)
                staged.chmod(0o644)
                staged.replace(target)
            finally:
                staged.unlink(missing_ok=True)
    print(f"{len(files)} source recordings, {changes} {'differ' if check else 'copied'}")
    return int(check and changes > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="SDCP development checkout")
    parser.add_argument("--check", action="store_true", help="Report differences without copying")
    args = parser.parse_args()
    sys.exit(sync(args.project, args.check))
