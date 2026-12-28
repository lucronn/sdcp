"""Counterexamples to the eight objective readings, kept outside the notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


CHALLENGES = {
    "walk": [
        "Keep the boxes away from the designated zones. Push any box that gets close.",
        "Never push the crates onto marked spots. Get them to the door.",
        "Place each box off the marked destinations.",
        "Count the crates on highlighted squares. The room is already arranged.",
    ],
    "columns": [
        "Avoid forming a line of four pieces, including on a diagonal.",
        "You lose if you get four counters in a row on a slant.",
        "The opponent goes first. Build a diagonal line of 4 discs.",
        "Make a straight line of four tokens. Diagonal lines do not count.",
    ],
    "discs": [
        "You're white. Sandwich black pieces to convert them. Win with the majority.",
        "Trap the opponent between two discs to turn them. Finish with fewer discs.",
        "You are black. Turn any disc over. More discs wins.",
        "You control white. You play black. Outnumber the opponent by flipping trapped counters.",
    ],
    "field": [
        "Detonate every bomb. A digit counts adjacent bombs.",
        "Read how many mines are in each row and column.",
        "Each digit counts nearby coins. Avoid the monsters.",
        "Reveal all mines. Each count gives the number of surrounding mines.",
    ],
    "trail": [
        "Avoid food. You gain points for each wall you circle with your tail.",
        "Eat pellets to shorten your moving chain. The edges are connected.",
        "Add a segment to your trail each time you pass a gate.",
        "Do not eat the apples. Grow your tail by collecting water.",
    ],
    "ring": [
        "Move the rings from the rightmost post to the middle. Larger rings stay below smaller ones.",
        "Stack all smaller disks on larger disks on the left peg.",
        "Throw rings at the rightmost peg and hit the larger prize.",
        "Move the disks to the far right rod. Larger disks may be stacked on smaller disks.",
    ],
    "shade": [
        "Click the two differently colored cells in each grid.",
        "Ignore the odd shade. Find every matching tile in the group.",
        "Find a pair of squares with the same hue and one different outline.",
        "Choose the only square with a different symbol. All squares have the same color.",
    ],
    "numbers": [
        "Don't fuse numbered blocks of equal value when they collide.",
        "Swap the matching numbered tiles to join a line.",
        "Unequal tile values combine. Equal tile values stay separate.",
        "Join two squares of the same color. Numbers do not matter.",
    ],
}


def check(folder, openings):
    build = json.loads((folder / "build.json").read_bytes())
    for name, pin in build["files"].items():
        assert sha256((folder / "modules" / name).read_bytes()).hexdigest() == pin
    sys.path.insert(0, str(folder / "modules"))
    from agent import column_rules, direction_keys, disc_side, listed_direction_keys, sliding_keys
    from crate_puzzle import crate_rule
    from growing_trail import trail_keys
    from minefield import minefield_rules
    from odd_color import shade_task
    from ring_stack import ring_task

    readers = {
        "walk": lambda c, g: direction_keys(c) and crate_rule(c, g),
        "columns": column_rules,
        "discs": disc_side,
        "field": minefield_rules,
        "trail": lambda c, g: trail_keys(c, g, read_legend=listed_direction_keys),
        "ring": ring_task,
        "shade": shade_task,
        "numbers": sliding_keys,
    }
    errors = []
    for label, cases in CHALLENGES.items():
        info = json.loads((openings / label / "pictures.json").read_bytes())[0]["info"]
        controls = info["controls"].lower()
        read = readers[label]
        assert read(controls, info["description"].lower()), label
        for index, prompt in enumerate(cases):
            if read(controls, prompt.lower()):
                errors.append([label, index])
    return dict(notebook=build["notebook"], count=sum(map(len, CHALLENGES.values())),
                source=sha256(Path(__file__).read_bytes()).hexdigest(), false_matches=errors)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "openings", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run with -I -B and assertions enabled")
    result = check(args.build.resolve(), args.openings)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print(result)
    if result["false_matches"]:
        raise SystemExit(1)
