"""Extract the exact route helpers used by the published state machine."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

MODULES = {
    'grid-routes': ('_OPEN','_edges','_neighbors','_directions','_check_grid','first_contacts','grid_routes'),
    'agent': ('DUNGEON_WIDTH','DUNGEON_KEYS','DUNGEON_WALLS','DUNGEON_STATIC','dungeon_routes','dungeon_passages',
              '_cell_charge_plan','_waypoint_charge','dungeon_charge_plan')
}


def extract(path):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == 'd75ba46360e9e25acdd80a11180e87db208ee033048ff905ecc7fd5159ca6ddd'
    cells = {c['id']:''.join(c['source']).split('\n',1)[-1] for c in json.loads(data)['cells']}
    assert Path(__file__).with_name('return_walk.py').read_text().strip() in cells['agent']
    parts = ['"""Verbatim helpers extracted from the frozen notebook by extract_helpers.py."""',
             'from collections import deque\nfrom functools import lru_cache\nfrom types import MappingProxyType']
    for module, required in MODULES.items():
        code = cells[module]
        lines = code.splitlines(keepends=True)
        seen = set()
        for node in ast.parse(code).body:
            if isinstance(node, ast.FunctionDef):
                name = node.name
                start = min([node.lineno]+[d.lineno for d in node.decorator_list])
            elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                name, start = node.targets[0].id, node.lineno
            else:
                continue
            if name in required:
                parts.append(''.join(lines[start-1:node.end_lineno]).rstrip())
                seen.add(name)
        assert seen == set(required)
    return '\n\n\n'.join(parts)+'\n'


if __name__=='__main__':
    sys.stdout.write(extract(Path(sys.argv[1])))
