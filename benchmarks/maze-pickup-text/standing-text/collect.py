"""Collect original JPEGs needed to independently replay the continued terrain checks."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
import tarfile


def keep(public,name,data):
    assert name==sha256(data).hexdigest()+'.jpg'
    for root in (public/'pictures',public.parent/'maze-adjacent-batteries/pictures'):
        path=root/name
        if path.exists():
            assert path.read_bytes()==data
            return
    (public/'pictures'/name).write_bytes(data)


def collect(work,public):
    trial=public/'standing-text'
    for name in ('march','june'):
        ledger=json.loads(gzip.decompress((trial/(name+'.json.gz')).read_bytes()))
        rows={r['frame']:r for r in ledger['turns']}
        needed={ledger['receipt']['practice_score']['picture']['frame']}
        for a,b in zip(ledger['turns'],ledger['turns'][1:]):
            if a['eligible'] and b['eligible'] and a['hud']['floor']!=b['hud']['floor']:
                needed.update((a['frame'],b['frame']))
                break
        for r in rows.values():
            for c in r['corrections']:
                g=r['grid_frames']
                needed.update(range(c['reference_frame']-4*g,r['frame']+3*g,g))
        for f in needed:
            key=rows[f]['image_sha256']+'.jpg'
            keep(public,key,(work/('persistent-'+name)/'pictures'/key).read_bytes())
    for f in (work/'persistent-oracle/oracle-pictures').glob('*.jpg'):
        keep(public,f.name,f.read_bytes())


def installed(work,public):
    expected={}
    for host in ('mac','linux'):
        ledger=json.loads(gzip.decompress((public/'standing-text'/(host+'-installed.json.gz')).read_bytes()))
        expected[host]={p['sha256']+'.jpg' for row in ledger['turns'] for p in row['terrain_pictures'] or []}
    mac={f.name:f for f in (work/'mac-persistent-installed/terrain-pictures').glob('*.jpg')}
    assert set(mac)==expected['mac']
    for name,f in mac.items():keep(public,name,f.read_bytes())
    with tarfile.open(work/'linux-persistent-originals.tar') as tar:
        assert {m.name for m in tar.getmembers()}==expected['linux']
        for m in tar.getmembers():
            assert m.isfile() and m.size<10_000_000
            keep(public,m.name,tar.extractfile(m).read())


if __name__=='__main__':
    (installed if sys.argv[3:]==['--installed'] else collect)(*map(Path,sys.argv[1:3]))
