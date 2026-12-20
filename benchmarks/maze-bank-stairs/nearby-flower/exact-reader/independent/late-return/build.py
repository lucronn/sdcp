"""Build the isolated game candidate from the exact archived parent notebook."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PARENT = '60f602b23de6fa50508956c14d3b3cd02a1b34175a3beaa9e8f4fa1837fdb393'


def build(parent, output):
    data = parent.read_bytes()
    assert sha256(data).hexdigest() == PARENT
    book = json.loads(data)
    cell, = [c for c in book['cells'] if c['id'] == 'agent']
    source = ''.join(cell['source'])
    additions = [
        ('class DungeonNavigator:', Path(__file__).with_name('return_walk.py').read_text() + '\n\nclass DungeonNavigator:'),
        ('        self.reversals = DungeonReversals()', '        self.reversals = DungeonReversals()\n        self.battery_return = BatteryReturn()'),
        ("        board_visible = cells.count('@')", """        frame = getattr(obs, 'frame', None)
        cadence = info.get('grid_frames')
        self.battery_return.observe(frame, cadence, getattr(obs, 'last_action', None) or {}, cells, hud)
        board_visible = cells.count('@')"""),
        ('        key = budget_move or key', """        key = budget_move or key
        if self.room_memory.reserves.target is None:
            proposed = key
            key = self.battery_return.choose(frame, cadence, pictured_cells, hud, key)
            redirected = redirected or key != proposed or self.battery_return.walks >= 3
        else:
            self.battery_return.clear()"""),
        ("        return Action('press_key', {'key': key}) if key else Action('skip', {})\n\n\n# Cavebots", """        if self.corridor is not None:
            self.battery_return.clear()
        return Action('press_key', {'key': key}) if key else Action('skip', {})


# Cavebots"""),
    ]
    for before, after in additions:
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source.split('\n', 1)[1], 'agent.py', 'exec')
    cell['source'] = source.splitlines(True)
    rebuilt = (json.dumps(book, indent=1) + '\n').encode()
    output.write_bytes(rebuilt)
    return sha256(rebuilt).hexdigest()


if __name__ == '__main__':
    print(build(*(Path(arg) for arg in sys.argv[1:])))
