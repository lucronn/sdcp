"""Keep the four organizer records and one copy of each original JPEG."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'visible-cap'))
from pack import pack

NAMES=[host+'-'+role for host in ('mac','linux') for role in ('installed','candidate')]


def package(root, *, directory=HERE):
    identities={}
    for name in NAMES:
        source=root/name/'notebook'
        identities[name]={p:sha256((source/p).read_bytes()).hexdigest() for p in ('agent.py','mask_windows.py')}
    with TemporaryDirectory(dir=directory) as tmp:
        out=Path(tmp)/'races.tar.xz'
        pack(root,out,NAMES)
        out.replace(directory/'races.tar.xz')
    (directory/'served.json').write_text(json.dumps(identities,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    package(parser.parse_args().work)
