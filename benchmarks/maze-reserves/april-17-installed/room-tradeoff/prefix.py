"""Replay the frozen participants against the public board readings and original opening pictures."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BUILD = run_path(str(HERE / "build.py"))
BASE = HERE.parent
HISTORICAL = (
    BUILD["BENCH"]
    / "maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue"
)
OPTICAL = HISTORICAL / "qualification/partial-readings"
PLAYER = run_path(str(OPTICAL / "replay.py"))


def run(kit, role):
    ids = BUILD["IDS"]
    with TemporaryDirectory() as folder:
        runtime = Path(folder) / "runtime"
        book = Path(folder) / "participant.ipynb"
        book.write_bytes(
            BUILD["PARENT"].read_bytes() if role == "parent" else BUILD["rebuild"](role)
        )
        PLAYER["build_runtime"](book, runtime, expected={"candidate": ids[role]})
        assert (
            sha256((runtime / "agent.py").read_bytes()).hexdigest()
            == ids[role + "_agent"]
        )
        episodes = [
            (
                "april",
                BASE / "installed-april-17.tar.xz",
                OPTICAL / "april-17/opening-images.tar.xz",
                False,
            )
        ]
        if role != "setting-only":
            independent = HISTORICAL / "three-move-detour/food-value"
            episodes.append(
                (
                    "june",
                    independent / "june-19-candidate.tar.xz",
                    independent / "opening-images.tar.zst",
                    True,
                )
            )
        reports = {}
        for label, archive, opening, minimal in episodes:
            with PLAYER["archived_inputs"](
                archive, opening, optical_opening=minimal
            ) as recorded:
                agent = PLAYER["LOAD_PLAYER"](book, kit, runtime)
                reports[label] = PLAYER["replay_decisions"](
                    agent,
                    ids[role],
                    recorded,
                    kit,
                    11996,
                    measure_images=True,
                    optical_opening=minimal,
                )
                reports[label]["recorded_notebook"] = json.loads(
                    (recorded / "served.json").read_bytes()
                )["notebook"]
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("role", choices=("parent", "setting-only", "candidate"))
    options = parser.parse_args()
    print(json.dumps(run(options.kit.resolve(), options.role), indent=2))
