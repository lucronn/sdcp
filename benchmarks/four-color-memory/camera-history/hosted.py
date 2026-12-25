"""Repeat the original packet and player checks on a fresh native Ubuntu machine."""

from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tarfile
from urllib.request import Request, urlopen

from common import HERE, PAIRED, read
from recheck import audit, save
from check_controls import check


def run(work):
    package = work / "package"
    evidence = work / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    bench = HERE.parents[1]
    stage = run_path(
        str(bench / "submission-output/public-roster/hosted-linux/prepare.py")
    )["stage"]
    stage(
        package,
        notebook_release=read(PAIRED / "release.json"),
        keep_source_archive=True,
    )
    kit = package / "kit"
    archives = work / "archives"
    checked = audit(archives, kit)
    assert checked == read(HERE / "rechecked.json")
    assert check(archives, kit) == read(HERE / "controls.json")
    diagnostic = work / "delay"
    diagnostic.mkdir()
    file = "delay-games.tar.gz"
    url = (
        "https://github.com/lucronn/sdcp/releases/download/practice-camera-history/"
        + file
    )
    with urlopen(
        Request(url, headers={"User-Agent": "SDCP camera verification"}), timeout=90
    ) as r:
        raw = r.read()
    assert sha256(raw).hexdigest() == read(HERE / "archives.json")[file]["sha256"]
    archive = work / file
    archive.write_bytes(raw)
    with tarfile.open(archive) as bundle:
        bundle.extractall(diagnostic / "games", filter="data")
    shutil.copyfile(HERE / "diagnostic-builds.json", diagnostic / "builds.json")
    shutil.copyfile(HERE / "delay-games.json", diagnostic / "games.json")
    replay_history = run_path(str(HERE / "replay.py"))["replay"]
    replayed = replay_history(diagnostic, kit, package, work / "servers")
    assert replayed == read(HERE / "replay.json")
    import os, platform

    save(
        evidence / "verification.json",
        dict(
            platform=platform.platform(),
            run=os.getenv("GITHUB_RUN_ID"),
            notebook=read(PAIRED / "candidate.json")["notebook"],
            games=len(checked),
            requests=sum(v["wire_requests"] for v in checked),
            replies=replayed["actual_turns"],
            matches_live=replayed["matches_live"],
            different_replies=replayed["different_replies"],
            first_difference=replayed["first_difference"],
            changed_request_frames=replayed["changed_request_frames"],
        ),
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
