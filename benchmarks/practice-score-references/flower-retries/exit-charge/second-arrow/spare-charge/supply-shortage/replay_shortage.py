"""Replay the separate shortage notebook and preserve the entry evidence available at each depletion."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay import CASES, RECORDS, REPLAY


def instrument(mod, records):
    observe = mod.MazeRoomMemory.observe

    def watched(memory, cells, hud, obs, base, visible):
        visit = memory.visit
        before = memory.saw_entry_shortage
        result = observe(memory, cells, hud, obs, base, visible)
        if (
            visit
            and visible
            and hud.get("battery") == 0
            and hud.get("floor") == visit[0][0]
            and not memory.visit
        ):
            opening = visit[0][1]
            walls = bytes(c == "#" for c in opening)
            supplies = tuple(i for i, c in enumerate(opening) if c in "b>")
            contacts = mod.first_contacts(
                mod.DUNGEON_WIDTH, walls, opening.index("@"), supplies, mod.DUNGEON_KEYS
            )
            records.append(
                dict(
                    frame=obs.frame,
                    floor=hud["floor"],
                    entry_charge=visit[3],
                    nearest=min((d for d, _ in contacts.values()), default=None),
                    enabled_before=before,
                    enabled_after=memory.saw_entry_shortage,
                )
            )
        return result

    mod.MazeRoomMemory.observe = watched


def measure(book, source, kit, local=None):
    ident = sha256(book.read_bytes()).hexdigest()
    assert ident == json.loads((HERE / "identity.json").read_bytes())["trial"]
    results = {}
    for name, archive in CASES.items():
        mod = REPLAY["LOAD_PLAYER"](book, kit, source)
        events = []
        instrument(mod, events)
        if local:
            game = REPLAY["replay_decisions"](
                mod,
                ident,
                local[name],
                kit,
                11996,
                optical_opening=True,
                measure_images=True,
            )
        else:
            extra = [
                RECORDS / "holdout-opening-images.tar.zst",
                HERE.parents[2] / "other-opening-images.tar.xz",
                HERE.parents[1] / "missing-opening-images.tar.xz",
            ]
            with REPLAY["archived_inputs"](
                archive,
                RECORDS / "opening-images.tar.zst",
                extra_opening_images=extra,
                optical_opening=True,
            ) as root:
                game = REPLAY["replay_decisions"](
                    mod,
                    ident,
                    root,
                    kit,
                    11996,
                    optical_opening=True,
                    measure_images=True,
                )
        assert game["status"] in ("matched", "different_action")
        results[name] = dict(decisions=game, depletions=events)
        print(name, game["matching_turns"], game.get("frame"), events[:1], flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("notebook", "source", "kit"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    assert measure(
        args.notebook.resolve(), args.source.resolve(), args.kit.resolve()
    ) == json.loads((HERE / "archive.json").read_bytes())
