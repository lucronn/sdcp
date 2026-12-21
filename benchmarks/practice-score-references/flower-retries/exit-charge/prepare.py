"""Rebuild the crossing player on top of the public flower-retry notebook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source_archive','destination','notebook'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    root,output=args.destination.resolve(),args.notebook.resolve()
    ids=json.loads((HERE/'identity.json').read_bytes())
    with TemporaryDirectory() as tmp:
        parent=Path(tmp)/'previous.ipynb'
        subprocess.run([sys.executable,str(HERE.parent/'prepare.py'),str(args.source_archive.resolve()),
                        str(root),str(parent)],check=True)
        assert sha256(parent.read_bytes()).hexdigest()==ids['parent']
    agent=root/'agent.py'
    assert sha256(agent.read_bytes()).hexdigest()==ids['parent_agent']
    subprocess.run(['patch','-p1','-i',str(HERE/'candidate.patch')],cwd=root,check=True)
    assert sha256(agent.read_bytes()).hexdigest()==ids['candidate_agent']
    shutil.copyfile(HERE/'test_crossing_routes.py',root/'tests/test_crossing_routes.py')
    subprocess.run([sys.executable,str(root/'build_submission.py'),str(output)],cwd=root,check=True)
    assert sha256(output.read_bytes()).hexdigest()==ids['candidate']
    print(ids['candidate'])
