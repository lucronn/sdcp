"""Verify slide completion and use a universally movable early direction."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


PARENT = "dc80406f5258e4459cfd81596d437bf0e9db724d894124864bf05bc228174742"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def revise(player):
    """Change only the numbered sliding planner in the pinned agent cell."""
    def after(anchor, extra):
        nonlocal player
        if player.count(anchor) != 1:
            raise ValueError(f"Expected one occurrence of {anchor!r}")
        player = player.replace(anchor, anchor + extra)

    majority = Path(__file__).with_name("majority.py.inc").read_text()
    start = player.index("def matches_merge_spawn(moved, observed):")
    player = player[:start] + majority.rstrip() + "\n\n\n" + player[start:]
    after("        self.motion = self.settling = None\n", "        self.expected = None\n")
    after("        turn = unanimous_merge_turn(motion.board, motion.direction)\n",
          "        if turn is None:\n"
          "            turn = majority_merge_turn(motion.board, motion.direction)\n")
    after("        self.settling = (now, middle, direction)\n",
          "        self.expected = None\n")
    after("            self.settling = None\n        if board == self.last_board and now - self.last_press < .6:\n"
          "            return 'skip', {}\n",
          "        # A moving tile may look like a readable board before the new tile exists.\n"
          "        if self.expected is not None and now - self.last_press < .6:\n"
          "            if not matches_merge_spawn(self.expected, board):\n"
          "                return 'skip', {}\n")
    after("        self.motion = SlideInMotion.watch(image, self.geometry, board, direction, obs)\n",
          "        if obs is not None:\n"
          "            self.expected = slide_move(board, direction)[0]\n")
    return player


def build(parent, source, output):
    original = parent.read_bytes()
    if sha256(original).hexdigest() != PARENT:
        raise ValueError("Expected the verified directed drag notebook")
    sys.path.insert(0, str(source))
    from notebook_imports import python_cells

    book = json.loads(original)
    cells = book["cells"]
    if cells[0]["id"] != "agent":
        raise ValueError("Unexpected agent cell")
    player = revise("".join(cells[0]["source"]))
    cells[0]["source"] = player.splitlines(keepends=True)
    payload = (json.dumps(book, indent=1) + "\n").encode()
    modules = dict(python_cells(json.loads(payload)))
    for name, body in modules.items():
        compile(body, name, "exec")
    stage = output / "modules"
    output.mkdir(parents=True, exist_ok=False)
    stage.mkdir()
    for name, body in modules.items():
        (stage / name).write_bytes(body)
    digest = sha256(payload).hexdigest()
    receipt = dict(mode="combined", release=RELEASE, parent=PARENT, notebook=digest,
                   size=len(payload), files={name: sha256(body).hexdigest() for name, body in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(payload)
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(digest, len(cells), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("source", type=Path, help="Installed source from bar-redraw")
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.parent, args.source.resolve(), args.output)
