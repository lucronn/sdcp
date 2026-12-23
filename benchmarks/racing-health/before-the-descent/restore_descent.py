"""Rebuild both public notebooks and rerun their organizer-packet audits after archive restore."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import shutil
import subprocess
import sys
import tarfile

from exposure import HERE, read


def rebuild(source, book, identity, helpers):
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == identity["agent"]
    subprocess.run(
        [sys.executable, "build_submission.py", book], cwd=source, check=True
    )
    assert sha256(book.read_bytes()).hexdigest() == identity["notebook"]
    (cell,) = [c for c in read(book)["cells"] if c["id"] == "native-helpers"]
    check = f"\nassert set(results)=={set(helpers)!r} and all(results.values())"
    subprocess.run(
        [sys.executable, "-c", "".join(cell["source"]) + check], cwd=source, check=True
    )


def audit_pair(folder, name, players, kit, study, *, health=None):
    health = study.parent if health is None else health
    (folder / "kit").symlink_to(kit, target_is_directory=True)
    for role in read(study / "builds.json"):
        (folder / role).symlink_to(players / role, target_is_directory=True)
        audit_file = folder / (role + "-audit.json")
        previously = read(audit_file)
        subprocess.run(
            [
                sys.executable,
                health / "racing-side-clearance/courses.py",
                folder,
                name,
                "--audit",
                role,
            ],
            env={**os.environ, "SDCP_CLEARANCE_STUDY": study.relative_to(health).as_posix()},
            check=True,
        )
        assert read(audit_file) == previously


def replay(downloads, root, kit, manifest, *, study=HERE):
    builds = read(study / "builds.json")
    helpers = read(study / "package.json")["native_helpers"]
    players = root / "rebuilt-players"
    players.mkdir()
    trial = players / "trial"
    original = players / "release"
    with tarfile.open(downloads / manifest["package"]["source"]["asset"]) as archive:
        archive.extractall(trial, filter="data")
    shutil.copytree(trial, original)
    subprocess.run(
        ["patch", "-R", "-p1", "-i", study / "planner.patch"], cwd=original, check=True
    )
    for role, identity in builds.items():
        rebuild(players / role, players / (role + ".ipynb"), identity, helpers)

    def audit(item):
        group, name = item
        audit_pair(root / group / name, name, players, kit, study)
        print(f"Replayed both notebooks from {group}/{name}", flush=True)

    cases = [
        (group, name)
        for group in ("roads", "repeat")
        for name in manifest["groups"].get(group, {})
    ]
    with ThreadPoolExecutor(max_workers=2) as workers:
        list(workers.map(audit, cases))
    return trial
