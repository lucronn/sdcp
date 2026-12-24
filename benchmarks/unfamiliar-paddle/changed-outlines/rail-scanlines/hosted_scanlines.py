"""Rebuild and exercise the three pinned notebook versions on an independent Linux host."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from build import BENCHMARKS, HERE, build
from fresh_games import run
from measure_players import compare


def compile_helpers(book, directory):
    cells = json.loads(book.read_bytes())['cells']
    cell, = [cell for cell in cells if cell['id'] == 'native-helpers']
    source = ''.join(cell['source']) + '\nassert len(results) == 6 and all(results.values())'
    subprocess.run([sys.executable, '-c', source], cwd=directory, check=True)


def main(root):
    root.mkdir()
    evidence = root / 'evidence'
    evidence.mkdir()
    pins = json.loads((HERE / 'builds.json').read_bytes())
    stage = run_path(str(BENCHMARKS / 'submission-output/public-roster/hosted-linux/prepare.py'))['stage']
    for name in ('selected', 'previous'):
        folder = root / name
        stage(folder, notebook_release=pins[name], keep_source_archive=True)
        compile_helpers(folder / 'sdcp-contest.ipynb', folder / 'source')
    kit = root / 'selected/kit'
    trial = root / 'trial'
    record = build(root / 'previous/practice-source.tar.gz', kit, trial)
    assert record == json.loads((HERE / 'package.json').read_bytes())
    sources = dict(selected=root/'selected/source', previous=root/'previous/source', trial=trial/'installed')
    compare(sources, kit, HERE.parents[1]/'pointer/acknowledged/mac', evidence/'recorded')
    court = root / 'kit'
    run_path(str(HERE.parents[1]/'prepare.py'))['prepare'](kit, court, None)
    games = root / 'games'
    run(games, court, trial/'installed', root/'selected/sdcp-contest.ipynb',
        trial/'sdcp-contest.ipynb', evidence/'fresh.json')
    run_path(str(BENCHMARKS/'mixed-practice-roster/evidence.py'))['archive'](games, evidence/'ubuntu-courts.tar.gz')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
