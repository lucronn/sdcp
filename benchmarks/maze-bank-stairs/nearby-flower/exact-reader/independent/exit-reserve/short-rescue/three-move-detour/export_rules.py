"""Export the two measured stair functions and check the public walking and motion helpers."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BODIES = run_path(str(HERE.parent / "export_rule.py"))["bodies"]
HEADER = '''"""Frozen stair rules exported by export_rules.py."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from chase_helpers import DUNGEON_WIDTH, dungeon_routes, flower_intercept_board

DUNGEON_KEYS = ('ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight')
'''


def export(parent, trial):
    identity = json.loads((HERE / "identity.json").read_bytes())
    helpers = {}
    for path in (HERE.parents[1] / "chase_helpers.py", HERE.parents[2] / "late-return/route_helpers.py"):
        helpers.update(BODIES(path.read_text()))
    output = [HEADER.rstrip()]
    for book, role, name in ((parent, "parent", "previous_stairs"), (trial, "candidate", "trial_stairs")):
        raw = book.read_bytes()
        assert sha256(raw).hexdigest() == identity[role]
        cell, = [c for c in json.loads(raw)["cells"] if c["id"] == "agent"]
        source = "".join(cell["source"]).split("\n",1)[1]
        bodies = BODIES(source)
        constants = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(source).body
                     if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                     and n.targets[0].id in ("DUNGEON_WIDTH", "DUNGEON_KEYS")}
        assert constants == dict(DUNGEON_WIDTH=30, DUNGEON_KEYS=("ArrowUp","ArrowDown","ArrowLeft","ArrowRight"))
        for helper in ("dungeon_routes", "dungeon_passages", "flower_intercept_board"):
            assert bodies[helper] == helpers[helper]
        output.append(bodies["bank_adjacent_stairs"].replace("def bank_adjacent_stairs(", "def " + name + "(", 1))
    return "\n\n\n".join(output) + "\n"


if __name__ == "__main__":
    sys.stdout.write(export(*(Path(a) for a in sys.argv[1:])))
