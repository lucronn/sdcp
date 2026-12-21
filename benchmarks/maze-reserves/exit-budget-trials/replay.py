"""Replay a frozen player on recorded organizer readings and report reserve changes."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


def replay(book, kit, library, board):
    source = run_path(str(library))
    player = source["PLAYER"]
    archive, opening, minimal = source["RECORDINGS"][board]
    ident = sha256(book.read_bytes()).hexdigest()
    events = []
    with TemporaryDirectory() as folder:
        runtime = Path(folder) / "native"
        player["build_runtime"](book, runtime, expected={"candidate": ident})
        with player["archived_inputs"](
            archive, opening, optical_opening=minimal
        ) as stream:
            agent = player["LOAD_PLAYER"](book, kit, runtime)
            step = agent.DungeonNavigator.step
            previous = None

            def observe(nav, obs, **kw):
                nonlocal previous
                action = step(nav, obs, **kw)
                memory = nav.room_memory
                reserve = memory.reserves
                match = getattr(reserve, "wall_match", None)
                state = (
                    (memory.floor, match[:2])
                    if match and reserve.target == match[1]
                    else None
                )
                if state != previous:
                    events.append(
                        {
                            "frame": obs.frame,
                            "floor": memory.floor,
                            "original": match[0] if match else None,
                            "effective": reserve.target,
                            "confirmed": state is not None,
                            "key": action.params.get("key"),
                        }
                    )
                    previous = state
                return action

            agent.DungeonNavigator.step = observe
            result = player["replay_decisions"](
                agent,
                ident,
                stream,
                kit,
                11996,
                measure_images=True,
                optical_opening=minimal,
            )
    return dict(**result, confirmed_transitions=events)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("notebook", type=Path)
    args.add_argument("kit", type=Path)
    args.add_argument("library", type=Path)
    args.add_argument("board")
    args.add_argument("out", type=Path)
    a = args.parse_args()
    result = replay(a.notebook, a.kit, a.library, a.board)
    a.out.write_text(json.dumps(result, indent=2) + "\n")
    print(
        a.board,
        result["status"],
        result["matching_turns"],
        len(result["confirmed_transitions"]),
    )
