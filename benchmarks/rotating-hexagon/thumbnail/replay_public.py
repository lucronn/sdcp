"""Replay the selected player's four archived public openings through the candidate."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from replay import HERE, read, save


def compare(root, trial, kit, racing, *, agent_sha256=None):
    sys.path[:0] = [str(trial), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools
    ids = read(HERE / 'builds.json')
    assert sha256((trial / 'agent.py').read_bytes()).hexdigest() == (agent_sha256 or ids['trial']['agent'])
    manifest = read(HERE.parent / 'contest/archives.json')['assets']
    results = {}
    for game in ('blarglike', 'cavebots', 'asteroid_capitalist'):
        path = root / game / (game + '.tar.zst')
        with path.open('rb') as data:
            assert file_digest(data, 'sha256').hexdigest() == manifest[game]['sha256']
        prefix = 'evidence/first/steering/'
        files = {}
        photos = {}
        with subprocess.Popen(['zstd', '-dc', path], stdout=subprocess.PIPE) as decomp:
            with tarfile.open(fileobj=decomp.stdout, mode='r|') as archive:
                for entry in archive:
                    if entry.isfile() and entry.name.startswith(prefix):
                        name = entry.name[len(prefix):]
                        if name.startswith('pictures/') and name.endswith('.jpg'):
                            blob = archive.extractfile(entry).read()
                            digest = sha256(blob).hexdigest()
                            assert name == 'pictures/' + digest + '.jpg'
                            photos[digest] = blob
                        elif name in ('pictures.json', 'turns.jsonl', 'practice.json'):
                            files[name] = archive.extractfile(entry).read()
            while decomp.stdout.read(65536):
                pass
            assert decomp.wait() == 0
        practice = json.loads(files['practice.json'])
        assert practice['notebook_sha256'] == ids['release']['notebook']
        turns = [json.loads(row) for row in files['turns.jsonl'].splitlines()]
        packets = json.loads(files['pictures.json'])
        base = packets[0]['info']
        catalog = tools(base['width'], base['height'])
        player = Agent()
        seen = set()
        for packet, turn in zip(packets, turns, strict=True):
            assert packet['frame'] == turn['frame'] and packet['image'] == turn['image_sha256']
            seen.update(t for t, _ in packet['recent'])
            info = {**base, **(packet.get('info') or {}), 'remaining_s': round(30 - packet['seconds'], 5)}
            obs = Observation(image=photos[packet['image']], elapsed_s=packet['seconds'], frame=packet['frame'],
                              info=info, held=packet['held'], frames=[(t, photos[k]) for t, k in packet['recent']],
                              last_action=turn['previous'])
            action = player.step(obs, catalog)
            assert (action.tool, action.params) == (turn['tool'], turn['params']), (game, turn['frame'])
        assert len(turns) == 149 and len(seen) == 596
        results[game] = dict(matching_decisions=len(turns), original_frames=len(seen),
                             distinct_pictures=len(photos), archive=manifest[game]['sha256'])
    # Off Line reads the previously scheduled key program. The short camera logs
    # omit it, so use an original race that retained each complete SDK request.
    sys.path.insert(0, str(HERE.parent / 'contest'))
    from history import PRIOR, replay_road
    course = 'o'
    archive = read(PRIOR / 'archives.json')['primary'][course]
    _, race = replay_road(('primary', course, archive, trial, kit, racing))
    assert race['controls'] > 0 and race['changed'] == []
    results['off_line'] = dict(course=course, matching_decisions=race['controls'], archive=archive['sha256'])
    return results


if __name__ == '__main__':
    result = compare(*map(Path, sys.argv[1:5]))
    save(Path(sys.argv[5]), result)
    print(result)
