"""Replay the notebook's decision code on the optical readings from seven published games."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[3]/'maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue'
RECORDS = OLD/'three-move-detour/food-value'
REPLAY = run_path(str(OLD/'qualification/partial-readings/replay.py'))
GAMES = {'december-earlier': RECORDS/'december-11-candidate.tar.xz',
         'december-selected': HERE.parent/'retention-2026-12-11.tar.xz',
         'september-selected': HERE.parent/'trial.tar.xz',
         'june-selected': HERE.parent/'retention-2026-06-08.tar.xz',
         'later-selected': HERE.parent/'retention-2026-12-21.tar.xz',
         'april-earlier': RECORDS/'april-11-priced.tar.xz',
         'june19-earlier': RECORDS/'june-19-candidate.tar.xz'}


def instrument(mod, rows, *, junction=False):
    original = mod.DungeonNavigator.step
    decision = getattr(mod.DungeonNavigator, '_step', original)

    def inspect(navigator, obs):
        first, last = (2908,2920) if junction else (2820,2848)
        if not first <= obs.frame <= last:
            return original(navigator, obs)
        entry = dict(frame=obs.frame, seconds=obs.elapsed_s)

        def trace(frame, event, arg):
            if frame.f_code is decision.__code__ and event == 'return':
                values = frame.f_locals
                entry.update({k: values.get(k) for k in
                              ('key','budget_move','recalled','crossing_key','redirected','state','follow')})
                cells = values.get('pictured_cells')
                if cells and values.get('key') and values.get('state'):
                    pair = mod.dungeon_corridor(obs, cells, values['state'], values['key'],
                                charge_route_radius=navigator.chase.radius if navigator.active_charge_route else None)
                    if pair:
                        entry['eligible_second'] = [pair.second_key, pair.middle, pair.end]
            return trace

        sys.settrace(trace)
        try:
            action = original(navigator, obs)
        finally:
            sys.settrace(None)
        entry['actual'] = action.params.get('key', action.tool)
        pair = navigator.corridor
        if pair:
            entry['corridor'] = [pair.second_key, pair.middle, pair.end, pair.sent]
        memory = getattr(navigator.room_memory, 'crossings', None)
        if memory and memory.follow:
            start = len(memory.steps)
            entry['remembered'] = [list(s[1:]) for s in memory.follow[start:start + 4]]
            if junction:
                cells, hud = navigator.last_scene
                charge = hud['battery']
                walls = bytes(c == '#' for c in cells)
                batteries = tuple(i for i,c in enumerate(cells) if c == 'b')
                entry['stationary_now'] = mod._waypoint_charge(walls,batteries,cells.index('@'),cells.index('>'),charge)[0]
                entry['recalled_now'] = memory.priced(memory.follow[start:],charge)
                entry['outgoing_target'] = navigator.room_memory.reserves.target
        rows.append(entry)
        return action
    mod.DungeonNavigator.step = inspect


def check(mode, book, source, kit):
    ids = json.loads((HERE/'identity.json').read_bytes())
    earlier = json.loads((HERE.parent/'identity.json').read_bytes())['selected']
    digest = sha256(book.read_bytes()).hexdigest()
    assert digest == {'trial': ids['candidate'], 'junction': ids['candidate'], 'selected': ids['parent'], 'earlier': earlier}[mode]
    mod = REPLAY['LOAD_PLAYER'](book, kit, source)
    traced, results = [], {}
    all_games = mode == 'trial'
    if not all_games:
        instrument(mod, traced, junction=mode=='junction')
    for name in (GAMES if all_games else ['december-earlier']):
        extra = [RECORDS/'holdout-opening-images.tar.zst', HERE.parent/'other-opening-images.tar.xz',
                 HERE/'missing-opening-images.tar.xz']
        with REPLAY['archived_inputs'](GAMES[name], RECORDS/'opening-images.tar.zst',
                                       extra_opening_images=extra, optical_opening=True) as root:
            stop = 11996 if all_games else (2920 if mode=='junction' else 2848)
            output = REPLAY['replay_decisions'](mod, digest, root, kit, stop,
                                               optical_opening=True, measure_images=True)
            results[name] = output
            print(name, output['status'], output['matching_turns'])
    if all_games:
        expected, actual = 'archive.json', results
    else:
        expected, actual = mode+'-fork.json', dict(replay=results['december-earlier'], turns=traced)
    assert json.loads(json.dumps(actual)) == json.loads((HERE/expected).read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role',choices=('trial','selected','earlier','junction'))
    for key in ('notebook','source','kit'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    check(args.role,args.notebook.resolve(),args.source.resolve(),args.kit.resolve())
