"""Read a registered steering difference from both original racing cameras."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from exchange import HERE, HEALTH, PARENTS, ROADS, ROLES, SUITE, read, save

sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import parsed, steering
from t_assess import keys_at


def choices(captures):
    result = {}
    for road,(group,seed) in ROADS.items():
        pair = read(PARENTS / (group + '.json'))
        rows = pair['roads'][road]
        assert all(r['complete'] and r['controls']==599 and r['camera_frames']==2396 for r in rows.values())
        folder = captures / group / road
        parents = {role: folder / (road+'-'+role) for role in ROLES}
        diff = steering(parents['release'], parents['trial'])
        assert diff == pair['comparisons'][road]
        crossing = SUITE.get('later_turns', {}).get(road)
        if crossing:
            evidence = read(HEALTH / crossing)
            later = evidence['release']
            assert later == evidence['trial']
            tick, picture = later['frame'], later['picture']
            first_effect = later['first_different_picture']
            assert tick > diff['first_different_request']
        else:
            tick = diff['first_different_request']
            picture, other_picture = diff['picture_at_request']
            assert picture == other_picture
            first_effect = diff['first_different_picture']
        target = dict(seed=seed, frame=tick, picture=picture, layout=rows['release']['layout'])
        for role, path in parents.items():
            receipt = read(path/'practice.json')
            assert receipt['practice_racing_layout']['seed'] == seed
            assert receipt['notebook_sha256'] == read(PARENTS/'builds.json')[role]['notebook']
            turn = next(r for r in parsed(path,'turns.jsonl') if r['frame']==tick)
            assert turn['image_sha256'] == picture
            assert sha256((path / 'pictures' / (picture + '.jpg')).read_bytes()).hexdigest() == picture
            keys = keys_at(path, tick)
            assert keys is not None
            if crossing:
                assert keys == later['applied'][role]
            target[role] = dict(action=[turn['tool'],turn['params']],keys=keys)
        earliest = next(i for i,(a,b) in enumerate(zip(target['release']['keys'],target['trial']['keys'],strict=True)) if a!=b)
        target['first_possible_picture'] = tick + 5 + earliest
        assert first_effect >= target['first_possible_picture']
        result[road] = target
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('captures',type=Path)
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    measured = choices(args.captures)
    if args.check:
        assert measured == read(HERE/'choices.json')
    else:
        save(HERE/'choices.json',measured)
