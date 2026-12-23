"""Replay the puzzle notebook on the selected racer's 46 original observation and input histories."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from play_pair import BENCH, HERE, PUZZLE, acquire, read, stage
from hashlib import sha256
import subprocess
from urllib.request import urlopen
import shutil

HEALTH = BENCH / 'racing-health'
PRIOR = HEALTH / 'next-program-clearance'
sys.path.insert(0, str(HEALTH / 'steering-timeline'))
from observe import inspect
sys.path.insert(0, str(HEALTH / 'visible-lookahead'))
from race_archives import unpack_archive


def replay_road(job):
    from json import loads
    group, name, archive, source, kit, local = job
    ids = read(PUZZLE / 'turns/builds.json')
    sys.path[:0] = [str(source), str(kit)]
    with TemporaryDirectory() as scratch:
        temp = Path(scratch)
        if local is None:
            path = temp / 'road.tar.zst'
            with urlopen(archive['url'], timeout=90) as response, path.open('wb') as out:
                shutil.copyfileobj(response, out)
        else:
            path = local / group / (name+'.tar.zst')
        unpack_archive(archive, path, temp / 'originals')
        folder = temp / 'originals' / (name+'-trial')
        recorded = read(folder / 'practice.json')
        assert recorded['notebook_sha256'] == ids['release']['notebook'] and recorded['source_sha256'] == ids['release']['agent']
        checked = inspect(folder, 'trial', replay_only=True, builds=ids)
        entries = [loads(line) for line in (folder / 'turns.jsonl').read_bytes().splitlines()]
        changed = []
        for earlier, now in zip(entries, checked['choices'], strict=True):
            assert earlier['image_sha256'] == now['image'] and earlier['frame'] == now['frame']
            if [earlier['tool'], earlier['params']] != now['choice']:
                changed.append(dict(frame=now['frame'], picture=now['image'], original=[earlier['tool'],earlier['params']], candidate=now['choice']))
        assert len(changed) + checked['matches'] == len(entries) == recorded['steps']
        return name, dict(archive=archive['sha256'], controls=len(entries), changed=changed)


def compare(source, kit, local, *, agent_sha256=None):
    expected = agent_sha256 if agent_sha256 is not None else read(PUZZLE/'turns/builds.json')['trial']['agent']
    assert sha256((source/'agent.py').read_bytes()).hexdigest() == expected
    repeats = read(PRIOR/'repeats.json')
    archives = read(PRIOR/'archives.json')
    jobs = []
    for group in ('primary', 'remaining', 'unseen'):
        for name in read(PRIOR / (group+'.json'))['roads']:
            actual = group+'-repeat' if name in repeats.get(group, []) else group
            jobs.append((actual,name,archives[actual][name],source,kit,local))
    assert len({job[1] for job in jobs}) == len(jobs) == 46
    with ProcessPoolExecutor(2) as pool:
        roads = dict(pool.map(replay_road, jobs))
    return dict(roads=roads, controls=sum(r['controls'] for r in roads.values()), changed=sum(len(r['changed']) for r in roads.values()))


if __name__ == '__main__':
    import json
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--local-archives', type=Path)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--kit', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if bool(args.source) != bool(args.kit):
        parser.error('Supply both the source and the organizer kit, or prepare them from published sources.')
    if args.source:
        source, kit = args.source.resolve(), args.kit.resolve()
    else:
        root = args.directory.resolve()
        root.mkdir()
        stage(root/'organizer',notebook_release=read(PUZZLE/'release.json'))
        source, notebook = acquire(root, 'steering')
        kit = root/'organizer/kit'
        cell, = [c for c in read(notebook)['cells'] if c['id']=='native-helpers']
        subprocess.run([sys.executable,'-c',''.join(cell['source'])+'\nassert all(results.values())'],cwd=source,check=True)
    results = compare(source,kit,args.local_archives)
    if args.check:
        assert results == read(HERE/'racing-history.json')
    else:
        (HERE/'racing-history.json').write_text(json.dumps(results, indent=2)+'\n')
    print(len(results['roads']), 'roads,',results['controls'],'original requests,',results['changed'],'changed responses')
