"""Compare earlier non-block decisions with the selected notebook's verified records."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from build_player import HERE, SELECTED, PARENT, digest, read


def mixed(book, reader, kit, rings, starters, larger):
    sys.path.insert(0, str(SELECTED.parent / "harvest-step"))
    from other_controls import mixed as replay

    assert digest(book) == read(HERE / "package.json")["notebook"]
    sys.path[:0] = [str(kit), str(reader)]
    return replay(book, reader, kit, rings, starters, larger)


def mazes(player, kit, cache):
    sys.path.insert(0, str(SELECTED))
    from check_steps import observe, verify_event
    from fresh import load_case, replay_camera

    plan = read(SELECTED / "series.json")
    index = read(SELECTED / "series-archives.json")
    expected = read(SELECTED / "results.json")
    pin = read(HERE / "package.json")
    assert digest(player.parent / "sdcp-contest.ipynb") == pin["notebook"]
    assert digest(player / "falling_blocks.py") == read(HERE / "protocol.json")["modules"]["trial"]
    results = {}
    cache.mkdir(parents=True, exist_ok=True)
    for case in plan["days"]:
        rows, _, _, _, camera = load_case(case, "trial", plan, index, cache, study=SELECTED)
        report = replay_camera(player, kit, cache, camera, index, rows, pin, monitor=observe)
        assert report["first_change"] is None and report["matched"] == 1199
        events = [verify_event(rows, event) for event in report["decisions"]]
        assert json.loads(json.dumps(events)) == expected["boards"][case]["steps"]
        results[case] = dict(replies=report["matched"], confirmed=len(events),
                             forks=sum(e["route"]["tied_cases"] > 0 for e in events),
                             camera=report["camera_sha256"])
    return dict(notebook=pin["notebook"], games=results)


def verify(folder):
    trial = read(HERE / "package.json")
    parent = read(PARENT / "package.json")
    selected = read(SELECTED / "package.json")
    assert trial["parent"] == parent["source"] and parent["parent"] == selected["source"]
    previous = read(PARENT / "regression.json")
    assert previous["trial"] == parent["notebook"] and previous["selected"] == selected["notebook"]
    hashes = {}
    for name in ("racing", "instructions", "mixed", "mazes"):
        path = folder / (name + ".json")
        current = read(path)
        assert current.pop("notebook") == trial["notebook"]
        if name == "mazes":
            assert current["games"] == read(SELECTED / "delivery.json")["new_mazes"]
            maze_turns = sum(board["replies"] for board in current["games"].values())
        else:
            expected = read(PARENT / "controls" / path.name)
            assert expected.pop("notebook") == parent["notebook"]
            assert current == expected, name
        hashes[name] = digest(path)
    counts = dict(previous["matched"])
    del counts["blocks"]
    counts["new_mazes"] = maze_turns
    assert sum(counts.values()) == 24700
    return dict(passed=True, selected=selected["notebook"], trial=trial["notebook"],
                matched=counts, files=hashes)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    tasks = parser.add_mutually_exclusive_group(required=True)
    tasks.add_argument("--mixed", type=Path, nargs=6, metavar=("BOOK", "READER", "KIT", "RINGS", "STARTERS", "LARGER"))
    tasks.add_argument("--mazes", type=Path, nargs=3, metavar=("PLAYER", "KIT", "CACHE"))
    tasks.add_argument("--verify", type=Path)
    if not __debug__:
        parser.error("Run with assertions enabled")
    args = parser.parse_args()
    if args.mixed:
        result = mixed(*(p.resolve() for p in args.mixed))
    elif args.mazes:
        result = mazes(*(p.resolve() for p in args.mazes))
    else:
        result = verify(args.verify)
    print(json.dumps(result, indent=2, allow_nan=False))
