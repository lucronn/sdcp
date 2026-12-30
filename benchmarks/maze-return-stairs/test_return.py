"""Check the installed retry rule through normal turn processing on a controlled board."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch


def turn(frame, previous, changes):
    receipt = dict(frame=frame, ok=True, tool=previous, run_frame=frame-3, received_frame=frame-2)
    receipt.update(changes)
    return SimpleNamespace(frame=frame, elapsed_s=frame/20, last_action=receipt,
                           image=str(frame).encode(), info=dict(fps=20, grid_frames=4, width=1600,
                                                               height=1000, remaining_s=600-frame/20))


def room(player, exit_tile, objects):
    cells = ["#"] * 600
    for y in range(4, 12):
        cells[y*30+4:y*30+15] = ["."] * 11
    cells[player], cells[exit_tile] = "@", ">"
    for index, value in objects.items():
        cells[index] = value
    return cells


def walk(*, retry=True, charge=18, floor=4, food=6, stair=218, last="ArrowUp",
         receipts=None, edit=None, tweak=None, redirect=False, reserve=None):
    nav = agent.DungeonNavigator()
    if retry:
        nav.choose_retry()
    positions = (219, 219, 189, 189, 219)
    proposals = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", last]
    actions = []
    with patch("agent.bloom_parity_move", return_value=None):
        for index, player in enumerate(positions):
            frame = 80 + index*4
            receipt = (receipts or {}).get(index, {})
            obs = turn(frame, actions[-1].tool if actions else "skip", receipt)
            hud = dict(floor=floor, nutrients=food, battery=charge-index//2, score=floor*food)
            board = room(player, stair, (edit or {}).get(index, {}))
            if tweak:
                tweak(index, obs, hud)
            if index == 4:
                nav.room_memory.reserves.target = reserve
                if redirect:
                    nav.room_memory.reserves.route = lambda *args: redirect
            with (patch("agent.dungeon_scene", return_value=(board, hud)),
                  patch.object(nav.chase, "decide", return_value=proposals[index])):
                actions.append(nav.step(obs))
    return [action.params.get("key", action.tool) for action in actions]


def check(control):
    prefix = ["ArrowUp", "skip", "ArrowDown", "skip"]
    results = {}

    def case(name, expected="ArrowUp", **options):
        actual = walk(**options)
        assert actual == prefix + [expected], (name, actual)
        results[name] = actual[-1]

    case("earlier_exit", "ArrowUp" if control else "ArrowLeft")
    case("right_exit", "ArrowUp" if control else "ArrowRight", stair=220)
    case("down_exit", "ArrowUp" if control else "ArrowDown", stair=249)
    # The opening charge planner heads directly for the staircase on this board.
    first = walk(retry=False)
    assert first == ["ArrowLeft", "skip", "skip", "skip", "ArrowLeft"], first
    results["first_attempt"] = first[-1]
    case("not_adjacent", stair=217)
    case("alternate_route", "ArrowRight", last="ArrowRight")
    case("more_charge", charge=30)
    case("food_below_floor", food=3)
    case("forced_route", "ArrowRight", redirect="ArrowRight")
    case("reserve_met", "ArrowUp" if control else "ArrowLeft", reserve=1)
    case("reserve_unmet", "ArrowUp", reserve=17, redirect="ArrowUp")
    case("reserve_route", "ArrowLeft", reserve=17)
    for tile in (188, 189, 190, 220, 249):
        for symbol in "bf":
            case(f"visible_{symbol}_{tile}", edit={4: {tile: symbol}})
    case("different_terrain", edit={2: {217: "#"}})
    for step in range(1, 5):
        frame = 80 + step*4
        for field, value in dict(ok=False, dropped=True, replaced=True, refused=True, notice="late",
                                 error="rejected", tool="wait", received_frame=frame+1,
                                 run_frame=frame-4, frame=frame-1).items():
            case(f"receipt_{step}_{field}", receipts={step: {field: value}})
    for field, value in dict(fps=25, grid_frames=3, width=1599, height=999, remaining_s=4).items():
        def change_clock(index, obs, hud):
            if index == 4:
                obs.info[field] = value
        # The existing deadline rule already banks this adjacent exit at four seconds.
        expected = "ArrowLeft" if field == "remaining_s" else "ArrowUp"
        case("clock_" + field, expected, tweak=change_clock)

    def broken_hud(index, obs, hud):
        if index == 2:
            hud["score"] = 0

    case("broken_hud", tweak=broken_hud)
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("notebook")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    root = args.release.resolve()
    pin = sha256((root / "sdcp-contest.ipynb").read_bytes()).hexdigest()
    manifest = json.loads((root / "build.json").read_text())
    assert manifest["notebook"] == args.notebook == pin
    for name, expected in manifest["files"].items():
        assert sha256((root / "modules" / name).read_bytes()).hexdigest() == expected
    sys.path[:0] = [str(root / "modules"), str(args.kit.resolve())]
    import agent
    result = check(pin == "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9")
    print(json.dumps(dict(notebook=pin, cases=len(result), decisions=result), indent=2))
