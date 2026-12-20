"""Export the exact chase functions used for the five-board survey from its pinned notebook."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

from build import PARENT

HERE = Path(__file__).resolve().parent
NAMES = {"flower_intercept_board", "tied_intercept_exit", "rescue_flower",
         "flower_on_battery_route", "viable_rescue_step"}


def functions(source):
    lines = source.splitlines(keepends=True)
    return {node.name: "".join(lines[min([node.lineno] + [v.lineno for v in node.decorator_list])-1:node.end_lineno]).rstrip()
            for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}


def extract(book):
    raw = book.read_bytes()
    assert sha256(raw).hexdigest() == PARENT
    cells = {c["id"]: "".join(c["source"]).split("\n", 1)[-1] for c in json.loads(raw)["cells"]}
    agent = functions(cells["agent"])
    routes = (HERE.parent / "late-return/route_helpers.py").read_text()
    for name, body in functions(routes).items():
        original = agent if name in agent else functions(cells["grid-routes"])
        assert body == original[name], name
    parts = [body for name, body in agent.items() if name in NAMES]
    assert len(parts) == len(NAMES)
    imports = ('"""Frozen maze helpers used in the archived chase comparison."""\n'
               'from functools import lru_cache\nfrom pathlib import Path\nimport sys\n\n'
               'sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "late-return"))\n'
               'from route_helpers import DUNGEON_WIDTH, dungeon_charge_plan, dungeon_passages, dungeon_routes')
    return "\n\n\n".join([imports, *parts]) + "\n"


def load_model(args):
    if not args:
        import chase_helpers
        return chase_helpers
    from replay_prefix import load_player
    book, official, runtime = (Path(arg).resolve() for arg in args)
    assert sha256(book.read_bytes()).hexdigest() == PARENT
    return load_player(book, official, runtime)


if __name__ == "__main__":
    sys.stdout.write(extract(Path(sys.argv[1])))
