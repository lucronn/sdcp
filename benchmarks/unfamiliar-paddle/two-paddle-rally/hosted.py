"""Exercise both frozen players through the native Ubuntu organizer gateway."""
from pathlib import Path
from runpy import run_path
import json
import sys
import subprocess
from audit import run as audit
from play_pairs import run as play
from prepare_courts import prepare_courts

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def main(root):
    root.mkdir()
    evidence = root/'evidence'
    evidence.mkdir()
    pins = json.loads((HERE/'pins.json').read_bytes())
    parent = root/'parent'
    stage = run_path(str(BENCH/'submission-output/public-roster/hosted-linux/prepare.py'))['stage']
    stage(parent, notebook_release=dict(release='five-rail-rows', notebook=pins['parent'], source=pins['parent_source']),
          keep_source_archive=True)
    trial, kit = root/'trial', parent/'kit'
    subprocess.run([sys.executable,HERE/'build.py',parent/'practice-source.tar.gz',kit,trial], check=True)
    built = json.loads((trial/'package.json').read_bytes())
    assert built == json.loads((HERE/'package.json').read_bytes())
    games = root/'games'
    games.mkdir()
    prepare_courts(kit,None,games)
    play(games,trial/'installed',parent/'sdcp-contest.ipynb',trial/'sdcp-contest.ipynb')
    result = audit(games)
    (evidence/'ubuntu.json').write_text(json.dumps(result,indent=2)+'\n')
    archive = run_path(str(BENCH/'mixed-practice-roster/evidence.py'))['archive']
    for name in ('standard-parent','standard-trial','wide-parent','wide-trial'):
        archive(games/name,evidence/('ubuntu-'+name+'.tar.gz'))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
