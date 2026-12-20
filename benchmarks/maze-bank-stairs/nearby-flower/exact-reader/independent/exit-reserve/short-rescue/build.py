"""Build the short-rescue entrant from the frozen three-move notebook."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PARENT = "b76bfebddafea722216fa3936144957c9f6bf9de61d46a486ce57e973400850a"


def change_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Expected one occurrence of {before!r}")
    return source.replace(before, after, 1)


def build(parent, destination):
    raw = parent.read_bytes()
    assert sha256(raw).hexdigest() == PARENT
    book = json.loads(raw)
    cell, = (c for c in book["cells"] if c["id"] == "agent")
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert magic == "%%writefile agent.py"
    signature = "def viable_rescue_step(cells, walls, batteries, player, stairs, charge, exit_charge, first, rescue):"
    source = change_once(source, signature, signature[:-2] + ", *, catch_horizon=0):")
    before = """    return first if after <= 0 else rescue


def equal_flower_approach"""
    after = """    if (after <= 0 and catch_horizon and 2 <= charge <= 24 and exit_charge <= 14
            and not any(cells[tile] in 'bf>' for tile, _ in neighbors)
            and len(cells) == 600 and cells.count('@') == cells.count('>') == 1
            and all(tile in '#.@bf>' for tile in cells)):
        blocked = tuple(2 if index == stairs else int(tile == '#') for index, tile in enumerate(cells))
        _, catch_after = flower_intercept_board(blocked)
        for flower, tile in enumerate(cells):
            if tile == 'f' and (catch_after(destination, flower, 2) > 0
                    or (catch_horizon == 3 and catch_after(destination, flower, 3) > 0)):
                return rescue
    return first if after <= 0 else rescue


def equal_flower_approach"""
    source = change_once(source, before, after)
    original = "                remaining, first, _ = dungeon_charge_plan(walls, batteries, player, stairs, charge)"
    source = change_once(source, original, original.replace("first, _", "first, refill"))
    before_call = "                                                 remaining, first, rescue)"
    after_call = """                                                 remaining, first, rescue, catch_horizon=(
                                                     (3 if refill is None else 2)
                                                     if hud.get('score') == floor * food else 0))"""
    source = change_once(source, before_call, after_call)
    compile(source, "agent.py", "exec")
    cell["source"] = (magic + "\n" + source).splitlines(keepends=True)
    result = (json.dumps(book, indent=1) + "\n").encode()
    destination.write_bytes(result)
    return dict(parent=PARENT, candidate=sha256(result).hexdigest(), agent_sha256=sha256(source.encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(build(*(Path(arg) for arg in sys.argv[1:])), indent=2))
