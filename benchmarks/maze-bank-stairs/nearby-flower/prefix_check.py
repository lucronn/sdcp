"""Check the replayed controls and three independent CPU profiles against the live circuit."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
from statistics import median
import tarfile

from play import TRIAL

HERE = Path(__file__).resolve().parent


def verify(asset=None):
    manifest = json.loads((HERE/'prefix-asset.json').read_bytes())
    with tarfile.open(HERE/'linux/profiled.tar.xz') as run:
        rows = [r for r in map(json.loads,run.extractfile('games/blarglike/turns.jsonl')) if r['frame']<=512]
    assert [r['frame'] for r in rows] == list(range(4,513,4))
    images = {r['image_sha256'] for r in rows}
    assert len(rows) == manifest['decisions'] and len(images) == manifest['pictures']
    if asset is not None:
        assert asset.stat().st_size == manifest['bytes']
        with asset.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest() == manifest['sha256']
        with tarfile.open(asset,'r|xz') as tape:
            seen = set()
            verified_turns = False
            for item in tape:
                data = tape.extractfile(item).read()
                if item.name == 'turns.jsonl':
                    packed = list(map(json.loads,data.splitlines()))
                    keys = ('frame','seconds','grid_frames','fps','image_sha256','tool','params','previous')
                    assert packed == [{k:r[k] for k in keys} for r in rows]
                    verified_turns = True
                else:
                    digest = sha256(data).hexdigest()
                    assert item.name == f'pictures/{digest}.jpg' and digest not in seen
                    seen.add(digest)
            assert verified_turns and seen == images
    actions = [[r['frame'],r['image_sha256'],r['tool'],r['params']] for r in rows]
    action_hash = sha256(json.dumps(actions,sort_keys=True).encode()).hexdigest()
    samples = json.loads((HERE/'linux-prefix-profile.json').read_bytes())
    assert len(samples) == 3
    for sample in samples:
        assert sample['notebook']==TRIAL and sample['frame']==512
        assert sample['picture']==rows[-1]['image_sha256'] and sample['matched']==len(rows)
        assert sample['actions_sha256']==action_hash
        for stage in sample['stages'].values():
            assert stage['calls']==1 and stage['cpu_ns']>=0 and stage['wall_ns']>0
    parts = {name:{key:round(median(r['stages'][name][key+'_ns'] for r in samples)/1e6,3)
                   for key in ('cpu','wall')} for name in samples[0]['stages']}
    return dict(replays=len(samples),matched_per_replay=len(rows),unique_pictures=len(images),
                actions_sha256=action_hash,median_ms_at_frame_512=parts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asset',type=Path)
    print(json.dumps(verify(parser.parse_args().asset),indent=2))
