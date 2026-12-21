"""Locate the first changed reply in the published maze games and record every observed handoff."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from source_replay import REPLAY, RECORDS

CASES = {
    name: HERE.parent / (name + ".tar.xz")
    for name in ("december", "september", "june", "later-december")
}
CASES.update(
    {
        "earlier-december": RECORDS / "december-11-candidate.tar.xz",
        "april": RECORDS / "april-11-priced.tar.xz",
        "june19": RECORDS / "june-19-candidate.tar.xz",
    }
)


def trace(module, records):
    original = module.CrossingRoutes.key_for_move

    def wrapped(memory, cells, player, stairs, charge, ordinary, reserve):
        before = memory.key()
        if before:
            route = memory.follow
            used = len(memory.steps)
        result = original(memory, cells, player, stairs, charge, ordinary, reserve)
        if before and result is None:
            dest = player + memory.OFFSETS[module.DUNGEON_KEYS.index(ordinary)]
            fuel = min(49, charge + 5) if cells[dest] == "b" else charge - 1
            batteries = tuple(i for i, c in enumerate(cells) if c == "b" and i != dest)
            exit_charge = (
                fuel
                if dest == stairs
                else module._waypoint_charge(
                    bytes(c == "#" for c in cells), batteries, dest, stairs, fuel
                )[0]
            )
            records.append(
                dict(
                    frame=memory.frame,
                    player=player,
                    first_landing=dest,
                    ordinary=ordinary,
                    recalled=before,
                    charge=charge,
                    reserve=reserve,
                    fixed_exit=exit_charge,
                    recalled_exit=memory.priced(route[used:], charge),
                )
            )
        return result

    module.CrossingRoutes.key_for_move = wrapped


def measure(book, source, kit, local=None):
    digest = sha256(book.read_bytes()).hexdigest()
    assert digest == json.loads((HERE / "identity.json").read_bytes())["trial"]
    output = {}
    for case, archive in CASES.items():
        mod = REPLAY["LOAD_PLAYER"](book, kit, source)
        events = []
        trace(mod, events)
        if local:
            result = REPLAY["replay_decisions"](
                mod,
                digest,
                local[case],
                kit,
                11996,
                optical_opening=True,
                measure_images=True,
            )
        else:
            supplements = [
                RECORDS / "holdout-opening-images.tar.zst",
                HERE.parents[1] / "other-opening-images.tar.xz",
                HERE.parent / "missing-opening-images.tar.xz",
            ]
            with REPLAY["archived_inputs"](
                archive,
                RECORDS / "opening-images.tar.zst",
                extra_opening_images=supplements,
                optical_opening=True,
            ) as root:
                result = REPLAY["replay_decisions"](
                    mod,
                    digest,
                    root,
                    kit,
                    11996,
                    optical_opening=True,
                    measure_images=True,
                )
        assert result["status"] in ("different_action", "matched")
        output[case] = dict(decisions=result, handoffs=events)
        print(
            case, result["matching_turns"], result.get("frame"), len(events), flush=True
        )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("notebook", "source", "kit"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    actual = measure(args.notebook.resolve(), args.source.resolve(), args.kit.resolve())
    assert actual == json.loads((HERE / "archive.json").read_bytes())
