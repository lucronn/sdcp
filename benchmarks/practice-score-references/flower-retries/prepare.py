"""Rebuild the candidate from the preceding public practice source."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('selected_source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('output_notebook', type=Path)
    args = parser.parse_args()
    dest = args.destination.resolve()
    output = args.output_notebook.resolve()
    ids = json.loads((HERE/'identity.json').read_bytes())
    subprocess.run([sys.executable, str(HERE.parent/'prepare.py'), str(args.selected_source), str(dest)], check=True)
    agent = dest/'agent.py'
    assert hashlib.sha256(agent.read_bytes()).hexdigest() == ids['selected_agent']
    subprocess.run(['patch','-p1','-i',str(HERE/'candidate.patch')],cwd=dest,check=True)
    assert hashlib.sha256(agent.read_bytes()).hexdigest() == ids['candidate_agent']
    shutil.copyfile(HERE/'test_flower_visits.py', dest/'tests/test_flower_visits.py')
    subprocess.run([sys.executable,str(dest/'build_submission.py'),str(output)],cwd=dest,check=True)
    assert hashlib.sha256(output.read_bytes()).hexdigest() == ids['candidate']
    print(ids['candidate'])
