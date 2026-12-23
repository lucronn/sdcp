"""Play the nine possible first arrow directions at the last decision before the recorded crash."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'visible-lookahead'))
from pair import check_player, game, read, save, stage

PARENT = HERE.parent/'refill-value'
KEYS = dict(idle=[], left=['ArrowLeft'], right=['ArrowRight'], up=['ArrowUp'], down=['ArrowDown'],
            ul=['ArrowUp','ArrowLeft'], ur=['ArrowUp','ArrowRight'],
            dl=['ArrowDown','ArrowLeft'], dr=['ArrowDown','ArrowRight'])
BATCHES = {'a': ('release','288-idle','288-up'), 'b': ('288-left','288-right','284-idle'),
           'c': ('288-down','288-ul','288-ur'), 'd': ('288-dl','288-dr')}


def pins():
    package = read(PARENT/'package.json')
    return dict(release='stripe-and-refills', notebook=package['notebook'], source=package['source'])


def diagnostic_source(case):
    frame, direction = case.split('-')
    assert frame in ('284','288') and direction in KEYS
    return f"""
# Single registered intervention for an independent practice recording.
_original_step = Agent.step

def _one_racing_probe(self, obs, tools):
    observed = _original_step(self, obs, tools)
    if obs.frame == {int(frame)}:
        from gga.protocol import Action
        keys = {KEYS[direction]!r}
        if not keys:
            return Action('skip', {{}})
        return Action('sequence', {{'steps': race_key_steps([keys] * 4)}})
    return observed

Agent.step = _one_racing_probe
"""


def build_case(base, folder, case, intervention=diagnostic_source):
    folder.mkdir(parents=True)
    (folder/'kit').symlink_to(base/'kit',target_is_directory=True)
    source = folder/'player'
    shutil.copytree(base/'source',source)
    if case != 'release':
        with (source/'agent.py').open('a') as f:
            f.write(intervention(case))
    book = folder/'player.ipynb'
    subprocess.run([sys.executable,'build_submission.py',book],cwd=source,check=True)
    identity = dict(notebook=sha256(book.read_bytes()).hexdigest(), agent=sha256((source/'agent.py').read_bytes()).hexdigest())
    if case == 'release':
        assert identity == read(PARENT/'builds.json')['trial']
    check_player(folder,'player',identity)
    return identity


def capture(root, batch, *, cases=None, intervention=diagnostic_source, runner=__file__):
    stage(root/'base',notebook_release=pins())
    out = root/'evidence'
    out.mkdir()
    seen = {}
    for case in (BATCHES[batch] if cases is None else cases):
        folder = root/case
        identity = build_case(root/'base',folder,case,intervention)
        subprocess.run([sys.executable,runner,folder,'--play'],check=True)
        race = folder/'s-player'
        receipt = read(race/'practice.json')
        assert receipt['notebook_sha256']==identity['notebook'] and receipt['source_sha256']==identity['agent']
        record = out/case
        record.mkdir()
        for name in ('practice.json','turns.jsonl','packets.jsonl','gga_run_details.json','submission.parquet','pictures'):
            shutil.move(race/name,record/name)
        for picture in (record/'pictures').glob('*.jpg'):
            first = seen.setdefault(picture.name,picture)
            if first != picture and picture.read_bytes() == first.read_bytes():
                picture.unlink()
                os.link(first,picture)
        save(record/'identity.json',identity)
        print(case,receipt['racing'],flush=True)
    shutil.copyfile(root/'base'/'stage.json',out/'stage.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--play',action='store_true')
    mode.add_argument('--batch',choices=BATCHES)
    args=parser.parse_args()
    if args.play:
        game(args.root.resolve(),'s','player',minutes=1/3,seed=410563)
    else:
        capture(args.root.resolve(),args.batch)
