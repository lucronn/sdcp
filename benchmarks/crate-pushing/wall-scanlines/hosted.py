"""Rebuild both downloads on Ubuntu, run the organizer games and time the original Ubuntu camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

from games import BENCH, HERE, HOST, read, run


def prepare_package(root,role):
    parent=read(HERE/'parent.json')
    if role=='trial':
        p=read(HERE/'package.json')
        pins=dict(release='warehouse-wall-scanlines',**{k:p[k] for k in ('source','notebook')})
    else:
        pins=parent
    run_path(str(HOST/'prepare.py'))['stage'](root,notebook_release=pins)
    helpers,=[cell for cell in read(root/'sdcp-contest.ipynb')['cells'] if cell['id']=='native-helpers']
    expected=read(HERE/'package.json')['native_helpers']
    code=''.join(helpers['source'])+'\nassert sorted(results)=='+repr(expected)+' and all(results.values())'
    subprocess.run([sys.executable,'-c',code],cwd=root/'source',check=True)


def run_all(root):
    old,new=root/'previous',root/'trial'
    prepare_package(old,'previous')
    prepare_package(new,'trial')
    out=root/'results'
    out.mkdir()
    original=root/'original'
    camera=root/'board-zero.tar.gz'
    with urlopen('https://github.com/lucronn/sdcp/releases/download/warehouse-wall-scanlines/board-zero.tar.gz',timeout=60) as response:
        camera.write_bytes(response.read())
    assert sha256(camera.read_bytes()).hexdigest()==read(HERE/'original.json')['sha256']
    with tarfile.open(camera) as tar:
        tar.extractall(original,filter='data')
    run(root/'games',new/'kit',old,new)
    archive=run_path(str(BENCH/'mixed-practice-roster/evidence.py'))['archive']
    receipt=archive(root/'games/records',out/'ubuntu-fresh.tar.gz')
    (out/'archive.json').write_text(json.dumps(receipt,indent=2)+'\n')
    subprocess.run([sys.executable,HERE/'replay.py','compare',old/'source',new/'source',new/'kit',
                    original/'ubuntu',out/'timing-ubuntu.json','ubuntu'],check=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('root',type=Path)
    run_all(p.parse_args().root)
