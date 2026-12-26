"""Run a registered camera or a fresh paired 2048 game under the real organizer."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from urllib.request import urlopen

from compare import HERE, panel
from live import play

BENCH = HERE.parents[1]
PARENT = BENCH / "worded-game-starts/direction-bindings/sentences"


def read(path):
    return json.loads(path.read_bytes())


def fresh(root, role, seed, package, kit, assets=None):
    play(
        root,
        role,
        seed,
        package,
        kit,
        assets,
        trial_study=HERE,
        seed_prefix="grid-observation-",
    )


def hosted(root, case):
    root.mkdir()
    is_live = case.startswith("seed-")
    roles = [case.split("-")[-1]] if is_live else ["previous", "trial"]
    prepare = run_path(
        str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py")
    )["stage"]
    build_helpers = run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"]
    for role in roles:
        study = PARENT if role == "previous" else HERE
        prepare(root / role, notebook_release=read(study / "release.json"))
        build_helpers(root / role)
    if is_live:
        fresh(root, role, case.split("-")[1], root / role, root / role / "kit")
        return
    pin = read(HERE / "cameras.json")["crowded-b" if case == "win-screen" else case]
    archive = root / "camera.tar.gz"
    with urlopen(pin["url"], timeout=120) as response, archive.open("wb") as out:
        from shutil import copyfileobj

        copyfileobj(response, out)
    assert (
        archive.stat().st_size == pin["bytes"]
        and sha256(archive.read_bytes()).hexdigest() == pin["sha256"]
    )
    camera = root / "camera"
    camera.mkdir()
    with tarfile.open(archive) as bundle:
        bundle.extractall(camera, filter="data")
    if case == "win-screen":
        from win_screen import panel as section_panel

        section_panel(
            root / "previous",
            root / "trial",
            root / "trial/kit",
            camera,
            root / "evidence" / case,
        )
        return
    panel(
        root / "previous",
        root / "trial",
        root / "trial/kit",
        camera,
        root / "evidence" / case,
    )


if __name__ == "__main__":
    command, root, *rest = sys.argv[1:]
    if command == "hosted":
        hosted(Path(root).resolve(), *rest)
    elif command == "fresh":
        role, seed, *paths = rest
        fresh(Path(root).resolve(), role, seed, *(Path(p).resolve() for p in paths))
    else:
        raise ValueError(command)
