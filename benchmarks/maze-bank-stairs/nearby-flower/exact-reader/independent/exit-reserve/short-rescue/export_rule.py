"""Export the changed function after checking its unchanged dependencies against the notebook."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def bodies(source):
    lines = source.splitlines()
    result = {}
    for node in ast.parse(source).body:
        if isinstance(node,ast.FunctionDef):
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            result[node.name] = "\n".join(lines[start-1:node.end_lineno])
    return result


def export(book):
    raw = book.read_bytes()
    identity = json.loads((HERE/"identity.json").read_bytes())
    assert sha256(raw).hexdigest() == identity["candidate"]
    cells = {c["id"]:"".join(c["source"]).partition("\n")[2] for c in json.loads(raw)["cells"]}
    assert sha256(cells["agent"].encode()).hexdigest() == identity["agent_sha256"]
    original = {**bodies(cells["grid-routes"]),**bodies(cells["agent"])}
    updated = "viable_rescue_step"
    for path in (HERE.parent/"chase_helpers.py",HERE.parents[1]/"late-return/route_helpers.py"):
        for name, body in bodies(path.read_text()).items():
            if name != updated:
                assert original[name] == body, name
    imports = ('"""Short-rescue rule from the frozen contestant; see export_rule.py."""\n'
               'from pathlib import Path\nimport sys\n\n'
               'sys.path.insert(0, str(Path(__file__).resolve().parent.parent))\n'
               'from chase_helpers import (dungeon_charge_plan, dungeon_passages, flower_intercept_board,\n'
               '                           flower_on_battery_route, rescue_flower)\n')
    return imports + "\n\n" + original[updated] + "\n"


if __name__ == "__main__":
    sys.stdout.write(export(Path(sys.argv[1])))
