"""Replay frozen participants on archived public pictures and record each observed retry choice."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PREVIOUS = run_path(str(HERE.parent / "room-tradeoff/prefix.py"))
PLAYER = PREVIOUS["PLAYER"]
PARENT = PREVIOUS["BUILD"]["PARENT"]


def replay(book, kit, archive, opening, minimal):
    ident = sha256(book.read_bytes()).hexdigest()
    with TemporaryDirectory() as directory:
        runtime = Path(directory) / "native"
        PLAYER["build_runtime"](book, runtime, expected={"candidate": ident})
        with PLAYER["archived_inputs"](
            archive, opening, optical_opening=minimal
        ) as inputs:
            agent = PLAYER["LOAD_PLAYER"](book, kit, runtime)
            choose = agent.DungeonNavigator.choose_retry
            choices = []

            def traced(nav):
                completed = dict(
                    setting=list(nav.setting),
                    charged=nav.use_charge_route,
                    peak=nav.run_peak,
                )
                choose(nav)
                choices.append(
                    dict(
                        completed=completed,
                        next_setting=list(nav.setting),
                        next_charged=nav.use_charge_route,
                        learned_reserves=len(nav.room_memory.reserves.targets),
                    )
                )

            agent.DungeonNavigator.choose_retry = traced
            result = PLAYER["replay_decisions"](
                agent,
                ident,
                inputs,
                kit,
                11996,
                measure_images=True,
                optical_opening=minimal,
            )
            result.update(
                retry_choices=choices,
                recorded_notebook=json.loads((inputs / "served.json").read_bytes())[
                    "notebook"
                ],
            )
            return result


HISTORICAL = PREVIOUS["HISTORICAL"] / "three-move-detour/food-value"
APRIL_IMAGES = PREVIOUS["OPTICAL"] / "april-17/opening-images.tar.xz"
RECORDINGS = {
    "april": (HERE.parent / "installed-april-17.tar.xz", APRIL_IMAGES, False),
    "trial": (HERE / "2026-04-17-candidate.tar.xz", APRIL_IMAGES, False),
    "june": (
        HISTORICAL / "june-19-candidate.tar.xz",
        HISTORICAL / "opening-images.tar.zst",
        True,
    ),
    "december11": (
        HISTORICAL / "december-11-candidate.tar.xz",
        HISTORICAL / "opening-images.tar.zst",
        True,
    ),
    "december21": (
        HISTORICAL / "december-holdout-candidate.tar.xz",
        HISTORICAL / "holdout-opening-images.tar.zst",
        True,
    ),
}


def run(kit, role, board):
    book = PARENT if role == "parent" else HERE / "candidate.ipynb"
    return replay(book, kit, *RECORDINGS[board])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("role", choices=("parent", "candidate"))
    parser.add_argument("board", choices=RECORDINGS)
    args = parser.parse_args()
    print(json.dumps(run(args.kit, args.role, args.board), indent=2))
