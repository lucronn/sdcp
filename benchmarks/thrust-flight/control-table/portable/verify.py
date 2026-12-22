"""Rebuild both notebooks and reproduce the scores from the public first-attempt recordings."""
import argparse
from pathlib import Path
from assess import CASES, HERE, IDS, measure, read
from play import build, digest
from prepare import fetch, verified
from run import unpack


def verify(root):
    root.mkdir(parents=True)
    builds = root/'sources'
    build(builds)
    games = root/'games'
    games.mkdir()
    archive = read(HERE/'archive.json')
    for case in [*CASES,'stock']:
        unpack(archive['games'][case],games/case)
    result = measure(games)
    assert result == read(HERE/'results.json')
    proof = read(HERE/'selection.json')
    assert proof['promoted']==result['qualified'] and proof['previous']==IDS['release']['notebook']
    assert proof['trial']==IDS['trial']['notebook'] and proof['selected']==IDS['trial' if proof['promoted'] else 'release']['notebook']
    if proof['promoted']:
        from package import package
        source = root/'practice-source.tar.gz'
        package(builds/'practice.tar.gz',source)
        assert digest(source)==proof['practice_source']
        for key,path in [('practice',source),('notebook',builds/'trial.ipynb')]:
            entry = archive[key]
            assert path.stat().st_size==entry['bytes']
            assert path.read_bytes()==verified(fetch(entry['url']),entry['sha256'],path.name)
    print('Rebuilt both participants and reproduced the six flights, eight stock games and selected notebook.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('root',type=Path)
    verify(cli.parse_args().root.resolve())
