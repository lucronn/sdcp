"""Independently build both frozen notebooks, time archived controls or run the fresh Ubuntu pair."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from replay import HERE, HEALTH, IDS, REG, ROLES, read, save

sys.path.insert(0, str(HEALTH / "visible-lookahead"))
from pair import check_player, game, role_report, stage
from prepare import fetch
from race_archives import unpack_archive

ROAD = "geometry"
COURSES = {ROAD: (REG["seed"], REG["seconds"], REG["order"][0])}


def prepare(root):
    release = read(HERE / "release.json")
    stage(root, notebook_release=release, keep_source_archive=True)
    (root / "release").symlink_to(root / "source", target_is_directory=True)
    (root / "release.ipynb").symlink_to(root / "sdcp-contest.ipynb")
    check_player(root, "release", IDS["release"])
    portable = root / "portable"
    subprocess.run(
        [
            sys.executable,
            HEALTH / "racing-side-clearance/release_package.py",
            root / "practice-source.tar.gz",
            root / "kit",
            portable,
            "--study",
            HERE,
        ],
        check=True,
    )
    assert read(portable / "package.json") == read(HERE / "package.json")
    (root / "trial").symlink_to(portable / "installed", target_is_directory=True)
    (root / "trial.ipynb").symlink_to(portable / "sdcp-contest.ipynb")
    check_player(root, "trial", IDS["trial"])
    save(root / "builds.json", IDS)
    save(
        root / "host.json",
        dict(
            system=platform.system(),
            machine=platform.machine(),
            run=os.environ.get("GITHUB_RUN_ID"),
            order=REG["order"],
            stage=read(root / "stage.json"),
        ),
    )


def restore_archives(root):
    manifest = read(HEALTH / REG["prior"] / "archives.json")["unseen"]
    dest = root / "recordings"
    dest.mkdir()

    def restore(name):
        entry = manifest[name]
        archive = dest / (name + ".tar.zst")
        archive.write_bytes(fetch(entry["url"]))
        unpack_archive(entry, archive, dest / name)
        archive.unlink()

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(restore, REG["timed"] + REG["replay"]))
    return dest


def host(root, mode):
    prepare(root)
    if mode == "archive":
        recordings = restore_archives(root)
        subprocess.run(
            [
                sys.executable,
                "-u",
                HERE / "replay.py",
                "measure",
                recordings,
                root,
                root / "cpu.json",
            ],
            check=True,
        )
        return
    for role in REG["order"]:
        subprocess.run([sys.executable, "-u", __file__, "play", root, role], check=True)
    for role in ROLES:
        subprocess.run(
            [sys.executable, "-u", __file__, "audit", root, role], check=True
        )
    subprocess.run(
        [sys.executable, HERE / "live.py", root, root / "live.json"], check=True
    )


if __name__ == "__main__":
    mode = sys.argv[1]
    root = Path(sys.argv[2]).resolve()
    if mode == "play":
        game(
            root,
            ROAD,
            sys.argv[3],
            minutes=REG["seconds"] / 60,
            seed=REG["seed"],
            profile_decisions=True,
        )
    elif mode == "audit":
        role_report(root, ROAD, sys.argv[3], audit=True, study=HERE, courses=COURSES)
    elif mode in ("archive", "fresh", "repeat"):
        host(root, mode)
    else:
        raise ValueError(mode)
