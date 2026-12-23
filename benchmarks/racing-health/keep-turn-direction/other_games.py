"""Replay the frozen race candidate on three stock openings and the released Hextris board."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import subprocess

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / 'visible-lookahead'))
from pair import inspect, read, save
from stock_outcome import result


def compare(stock, hex_archive, players, study=HERE):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent
    from gga.protocol import Observation, tools
    ids = read(study / 'builds.json')
    old = read(HEALTH / 'next-program-clearance/builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids['trial']['agent']
    games = {}
    for name in ('blarglike', 'cavebots', 'asteroid_capitalist'):
        folder = stock / name / 'players' / (name + '-trial')
        saved_path = sys.path[:]
        try:
            original = result(folder, players / 'trial', 'trial', name, builds=old)
        finally:
            sys.path[:] = saved_path
        replay = inspect(folder, 'trial', replay_only=True, builds=ids)
        assert original['complete'] and len(original['frames']) == 596
        assert len(original['controls']) == replay['matches'] == len(replay['choices']) == 149
        for (frame, tool, params), choice in zip(original['controls'], replay['choices'], strict=True):
            assert [tool, params] == choice['choice'] and original['frames'][frame] == choice['image']
        games[name] = dict(matching=149, camera_frames=596, notebook=old['trial']['notebook'])
    assets = read(HEALTH.parent / 'rotating-hexagon/thumbnail/archives.json')['assets']
    camera = assets['cameras']
    with hex_archive.open('rb') as stream:
        assert file_digest(stream, 'sha256').hexdigest() == camera['sha256']
    with TemporaryDirectory() as scratch:
        subprocess.run(['tar', '--zstd', '-xf', hex_archive, '-C', scratch, 'evidence/trial'], check=True)
        root = Path(scratch) / 'evidence/trial'
        assert read(root / 'practice.json')['notebook_sha256'] == assets['notebook']['sha256']
        packets = read(root / 'pictures.json')
        turns = [json.loads(l) for l in (root / 'turns.jsonl').read_bytes().splitlines()]
        info = packets[0]['info']
        catalog = tools(info['width'], info['height'])
        player = agent.Agent()
        seen = set()
        for packet, turn in zip(packets, turns, strict=True):
            recent = []
            for clock, key in packet['recent']:
                data = (root / 'pictures' / (key + '.jpg')).read_bytes()
                assert sha256(data).hexdigest() == key
                seen.add(clock)
                recent.append((clock, data))
            assert packet['frame'] == turn['frame'] and packet['image'] == packet['recent'][-1][1] == turn['image_sha256']
            obs = Observation(image=recent[-1][1], frame=packet['frame'], frames=recent, held=packet['held'],
                              info={**info, 'remaining_s': round(60 - packet['seconds'], 5)},
                              elapsed_s=packet['seconds'], last_action=turn['previous'])
            action = player.step(obs, catalog)
            assert (action.tool, action.params) == (turn['tool'], turn['params'])
        assert len(turns) == 299 and len(seen) == 1196
        games['hextris'] = dict(matching=len(turns), camera_frames=len(seen), notebook=assets['notebook']['sha256'])
    return dict(candidate=ids['trial']['notebook'], games=games)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('stock', 'hex_archive', 'players'):
        cli.add_argument(key, type=Path)
    cli.add_argument('--study', type=Path, default=HERE)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    study = args.study.resolve()
    data = compare(args.stock.resolve(), args.hex_archive.resolve(), args.players.resolve(), study)
    if args.check:
        assert data == read(study / 'other-games.json')
    else:
        save(study / 'other-games.json', data)
    print({k:v['matching'] for k,v in data['games'].items()})
