"""Exercise the frozen notebook's route decision at two recorded forks and their boundaries."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import tarfile

from replay_prefix import load_player
from qualify import EXPECTED


def evaluate(agent, cells, charge, proposed, enabled=True):
    player, stairs = cells.index("@"), cells.index(">")
    walls = tuple(tile == "#" for tile in cells)
    batteries = tuple(i for i, tile in enumerate(cells) if tile == "b")
    exit_charge, first, refill = agent.dungeon_charge_plan(walls, batteries, player, stairs, charge)
    chosen = next(tile for tile, key in agent.dungeon_passages(walls)[player] if key == proposed)
    after, _, _ = agent.dungeon_charge_plan(walls, batteries, chosen, stairs, charge - 1)
    arrow = agent.equal_flower_approach(cells, walls, batteries, player, stairs, charge,
                                        exit_charge, first, proposed, protect_exit=enabled)
    return dict(arrow=arrow, exit_charge=exit_charge, after_chase=after, affordable_battery=refill)


def verify(books, kit, runtime, archive):
    with tarfile.open(archive) as tape:
        forks = {r["frame"]: r for r in map(json.loads, tape.extractfile("turns.jsonl"))
                 if r["frame"] in (1532, 1884)}
    answer = {}
    for horizon, book in zip((2, 3), books, strict=True):
        assert sha256(book.read_bytes()).hexdigest() == EXPECTED[{2: "two", 3: "three"}[horizon]]
        agent = load_player(book, kit, runtime)
        result = {}
        for frame, expected in ((1532, "ArrowUp" if horizon == 2 else "ArrowDown"), (1884, "ArrowRight")):
            row = forks[frame]
            board, charge, proposed = list(row["maze_tiles"]), row["hud"]["battery"], row["key"]
            observed = evaluate(agent, board, charge, proposed)
            assert observed == dict(arrow=expected, exit_charge=2, after_chase=0, affordable_battery=None)
            disabled = evaluate(agent, board, charge, proposed, False)
            assert disabled["arrow"] == proposed
            result[str(frame)] = dict(recorded=observed, protection_off=disabled["arrow"])
            if frame != 1884:
                continue
            # Each variation changes one input of the pictured floor-13 case.
            low_reserve = evaluate(agent, board, charge - 1, proposed)
            positive_after = evaluate(agent, board, charge + 1, proposed)
            assert low_reserve["exit_charge"] == 1 and low_reserve["arrow"] == proposed
            assert positive_after["after_chase"] == 1 and positive_after["arrow"] == proposed
            with_pickup = board.copy()
            assert board[193] == "."
            with_pickup[193] = "b"
            reachable = evaluate(agent, with_pickup, charge, proposed)
            assert reachable["exit_charge"] == 2 and reachable["after_chase"] == 0
            assert reachable["affordable_battery"] and reachable["arrow"] == proposed
            incomplete = board.copy()
            player = board.index("@")
            far = next(i for i, tile in enumerate(board) if tile == "." and
                       abs(i // 30 - player // 30) + abs(i % 30 - player % 30) > 10)
            incomplete[far] = "?"
            unknown = evaluate(agent, incomplete, charge, proposed)
            assert unknown["arrow"] == proposed and unknown["exit_charge"] == 2
            result["single_input_variations"] = dict(low_reserve=low_reserve, positive_after=positive_after,
                                                      reachable_pickup=reachable, unknown_tile=unknown)
        answer[str(horizon)] = result
    return answer


if __name__ == "__main__":
    two, three, kit, runtime, archive = (Path(arg).resolve() for arg in sys.argv[1:])
    print(json.dumps(verify((two, three), kit, runtime, archive), indent=2))
