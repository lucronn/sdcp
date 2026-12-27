"""Check the same notebook against the selected player's 23,500 other inputs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from build_trial import BENCH, HERE, PARENT, digest, read

BLOCKS = BENCH / "falling-blocks/first-shift"
PACKAGE = read(HERE / "package.json")


def replay_blocks(book, player, reader, kit):
    sys.path.insert(0, str(BLOCKS))
    from verify_player import replay_boards, verify_modules

    sys.path[:0] = [str(player), str(reader), str(kit)]
    protocol = read(BLOCKS / "protocol.json")
    assert digest(book) == read(player / "listening.json")["notebook_sha256"] == PACKAGE["notebook"]
    files = verify_modules(player, book.read_bytes(), PACKAGE, protocol["modules"]["trial"])
    previous = read(PARENT / "controls.json")["installed"]["modules"]
    assert files.keys() == previous.keys()
    assert {name for name in files if files[name] != previous[name]} == {"agent.py", "jpeg_rows.py"}
    return dict(notebook=PACKAGE["notebook"], boards=replay_boards(player, protocol))


def replay_mix(book, reader, kit, rings, starters, larger):
    sys.path.insert(0, str(PARENT.parent / "harvest-step"))
    from other_controls import mixed

    assert digest(book) == PACKAGE["notebook"]
    sys.path[:0] = [str(kit), str(reader)]
    return mixed(book, reader, kit, rings, starters, larger)


def verify(folder):
    sys.path.insert(0, str(PARENT))
    from check_controls import mixed_changes

    baseline = read(PARENT / "controls.json")
    assert baseline["notebook"] == read(PARENT / "selection.json")["notebook"]
    expected = dict(racing=baseline["racing"], instructions=baseline["setup"],
                    mixed=baseline["mixed"], blocks=dict(boards=baseline["installed"]["blocks"]))
    results = {}
    for name, reference in expected.items():
        record = read(folder / (name + ".json"))
        assert record.pop("notebook") == PACKAGE["notebook"]
        if name == "mixed":
            older = read(PARENT.parent / "harvest-step/controls.json")
            record["maze"] = mixed_changes(older["mixed"]["maze"], record["maze"])
        assert record == reference, name
        results[name] = sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    counts = dict(racing=expected["racing"]["unchanged"], mixed=expected["mixed"]["unchanged"],
                  instructions=expected["instructions"]["matched"],
                  blocks=sum(board["replies"] for board in expected["blocks"]["boards"].values()),
                  prior_mazes=sum(expected[k]["maze"]["requests"] for k in ("racing", "mixed")))
    assert sum(counts.values()) == 23500 and counts["prior_mazes"] == 298
    return dict(selected=baseline["notebook"], trial=PACKAGE["notebook"], matched=counts, digests=results)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--mixed", type=Path, nargs=6, metavar=("BOOK", "READER", "KIT", "RINGS", "STARTERS", "LARGER"))
    task.add_argument("--blocks", type=Path, nargs=4, metavar=("BOOK", "PLAYER", "READER", "KIT"))
    task.add_argument("--verify", type=Path, metavar="RESULTS")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions to check the replays")
    if args.mixed:
        result = replay_mix(*(p.resolve() for p in args.mixed))
    elif args.blocks:
        result = replay_blocks(*(p.resolve() for p in args.blocks))
    else:
        result = verify(args.verify)
    print(json.dumps(result, indent=2))
