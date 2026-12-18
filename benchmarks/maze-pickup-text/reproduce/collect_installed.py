"""Collect only the hashed JPEGs cited by each installed practice observer."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import sys
import tarfile


def collect(public, local, archive, other=None):
    def keep(name,data):
        assert re.fullmatch(r'[0-9a-f]{64}\.jpg',name) and sha256(data).hexdigest()==name[:-4]
        for root in (public/'pictures',public.parent/'maze-adjacent-batteries/pictures'):
            dest=root/name
            if dest.exists():
                assert dest.read_bytes()==data
                return
        (public/'pictures'/name).write_bytes(data)
    def expected(host):
        ledger=json.loads(gzip.decompress((public/(host+'-installed.json.gz')).read_bytes()))
        return {p['sha256']+'.jpg' for r in ledger['turns'] for p in r['terrain_pictures'] or []}
    files={f.name:f for f in local.glob('*.jpg')}
    assert set(files)==expected('mac')
    for name,f in files.items():
        keep(name,f.read_bytes())
    if other is not None:
        additional={f.name:f for f in other.glob('*.jpg')}
        assert set(additional)==expected('mac-march12')
        for name,f in additional.items():
            keep(name,f.read_bytes())
    with tarfile.open(archive,'r') as tar:
        assert {m.name for m in tar}==expected('linux')
        for m in tar.getmembers():
            assert m.isfile() and m.size<10_000_000
            keep(m.name,tar.extractfile(m).read())


if __name__=='__main__':
    collect(*map(Path,sys.argv[1:]))
