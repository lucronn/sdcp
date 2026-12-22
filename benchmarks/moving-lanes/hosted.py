"""Run a frozen pair through the public organizer and preserve the first camera records."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

from referee import score
from stage import CASES, stage

HERE = Path(__file__).resolve().parent


def play(case, root, study=HERE):
    config = json.loads((HERE / 'practice.json').read_bytes())
    source_config = json.loads((study / 'practice.json').read_bytes())
    builds = json.loads((study / 'builds.json').read_bytes())
    base = root / 'organizer'
    pins = {k: source_config[k] for k in ('source', 'notebook')}
    pins['release'] = source_config['parent']
    runpy.run_path(str(HERE.parent / 'submission-output/public-roster/hosted-linux/prepare.py'))['stage'](
        base, notebook_release=pins)
    source = base / 'source'
    for patch in (*source_config.get('prerequisite_patches', ()), 'reader.patch'):
        subprocess.run(['patch','-p1','-i',study / patch], cwd=source, check=True)
    books = {'release':base / 'sdcp-contest.ipynb','trial':root / 'trial.ipynb'}
    subprocess.run([sys.executable,'build_submission.py',books['trial']], cwd=source, check=True)
    kit = root / 'fixture'
    stage(base / 'kit', root / 'upstream.tar.gz', kit, case)
    viewport, day, salt, _, _ = CASES[case]
    assert config['cases'][case] == [list(viewport), day, salt]
    results = {}
    for role in config['schedule'][case][1]:
        book = books[role]
        digest = sha256(book.read_bytes()).hexdigest()
        assert digest == builds[role]['notebook']
        target = root / 'cameras' / role
        target.parent.mkdir(exist_ok=True)
        subprocess.run([sys.executable,HERE.parent / 'unfamiliar-paddle/play.py',source,kit,book,target,
                        'crossing','--minutes','.5','--day',day,'--seed-salt',salt],check=True)
        results[role] = score(target, digest)
        (root / 'cameras' / (role+'-score.json')).write_text(json.dumps(results[role], indent=2)+'\n')
    assert results['release']['seed'] == results['trial']['seed']
    assert results['release']['opening'] == results['trial']['opening']
    success = all(s['clean'] for s in results.values()) and bool(results['trial']['crossings'])
    (root / 'cameras' / 'pair.json').write_text(json.dumps({'players':results,'passed':success},indent=2)+'\n')
    return success


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('case',choices=('a','b'))
    cli.add_argument('output',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    a = cli.parse_args()
    raise SystemExit(0 if play(a.case,a.output.resolve(),a.study.resolve()) else 1)
