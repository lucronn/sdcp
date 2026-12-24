"""Repeat the three cold camera comparisons with the exact packaged notebooks on Linux."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

from live import BENCH, HERE, PARENT, TRIAL
from openings import panel

ARCHIVE='bcd2227a1c6a12bb95692bd41bc41a0620a5b13705cba52fedf26ca9229e40b3'


def run(root):
    base=root/'base'
    helpers=runpy.run_path(str(BENCH/'submission-output/public-roster/hosted-linux/prepare.py'))
    helpers['stage'](base,notebook_release=PARENT)
    url='https://github.com/lucronn/sdcp/releases/download/first-matching-reader/three-game-openings.tar.zst'
    payload=helpers['verified'](helpers['fetch'](url),ARCHIVE,'three game openings')
    archive=root/'openings.tar.zst'
    archive.write_bytes(payload)
    subprocess.run(['tar','-xf',archive,'-C',root],check=True)
    release=base/'source'
    trial=root/'candidate'
    shutil.copytree(release,trial)
    subprocess.run(['patch','-p1','-i',HERE/'reader.patch'],cwd=trial,check=True)
    book=root/'candidate.ipynb'
    subprocess.run([sys.executable,'build_submission.py',book],cwd=trial,check=True)
    assert sha256(book.read_bytes()).hexdigest()==TRIAL
    for src,nb in [(release,base/'sdcp-contest.ipynb'),(trial,book)]:
        cell,=[c for c in json.loads(nb.read_bytes())['cells'] if c['id']=='native-helpers']
        subprocess.run([sys.executable,'-c',''.join(cell['source'])+'\nassert all(results.values())'],cwd=src,check=True)
    value=panel(release,trial,base/'kit',root/'openings',6)
    out=root/'routing'
    out.mkdir()
    (out/'ubuntu-cpu.json').write_text(json.dumps(value,indent=2)+'\n')
    assert all(g['identical_controls'] for g in value['games'].values())


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
