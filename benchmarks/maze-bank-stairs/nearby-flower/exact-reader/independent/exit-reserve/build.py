"""Rebuild the isolated maze candidate from its exact ten-minute parent."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PARENT = '60f602b23de6fa50508956c14d3b3cd02a1b34175a3beaa9e8f4fa1837fdb393'


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def build(parent, destination, horizon=2):
    assert horizon in (2,3)
    raw = parent.read_bytes()
    assert sha256(raw).hexdigest() == PARENT
    book = json.loads(raw)
    cell, = [c for c in book['cells'] if c['id']=='agent']
    source = ''.join(cell['source'])
    original = 'def equal_flower_approach(cells, walls, batteries, player, stairs, charge, exit_charge, first, proposed):'
    source = replace_once(source, original, original[:-2] + ', *, protect_exit=False):')
    before = """        if reserve == exit_charge and distances(other) == original:
            return key
    return proposed"""
    after = """        if reserve == exit_charge and distances(other) == original:
            return key
    if protect_exit and exit_charge >= 2 and after <= 0 and all(c in '#.@bf>' for c in cells):
        _, _, refill = dungeon_charge_plan(walls, batteries, player, stairs, charge)
        if refill is None:
            blocked = tuple(2 if i == stairs else int(c == '#') for i, c in enumerate(cells))
            _, catch_after = flower_intercept_board(blocked)
            if not any(catch_after(chosen, flower, 2) > 0 for flower in flowers):
                return first
    return proposed"""
    source = replace_once(source, before, after.replace('chosen, flower, 2)', f'chosen, flower, {horizon})'))
    old = '                                                    remaining, first, key)'
    new = """                                                    remaining, first, key, protect_exit=(
                                                        self.room_memory.reserves.target is None
                                                        and hud.get('score') == floor * food))"""
    source = replace_once(source, old, new)
    compile(source.split('\n',1)[1],'agent.py','exec')
    cell['source'] = source.splitlines(True)
    new_bytes = (json.dumps(book,indent=1)+'\n').encode()
    destination.write_bytes(new_bytes)
    return dict(parent=PARENT, candidate=sha256(new_bytes).hexdigest(),
                agent_sha256=sha256(source.split('\n',1)[1].encode()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(build(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3])),indent=2))
