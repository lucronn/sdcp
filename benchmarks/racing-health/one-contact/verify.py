"""Download the original games and reproduce the registered contestant decision."""
import argparse
from pathlib import Path

from race_pair import COURSES, STUDY, build, read
from compare import compare
from paths import explain
from run import unpack


def verify(root):
    root.mkdir(parents=True)
    sources = root/'sources'
    build(sources)
    files = read(STUDY/'archive.json')
    races = root/'races'
    races.mkdir()
    for name in COURSES:
        unpack(files['races'][name], races/name)
    result = compare(races,sources)
    assert result == read(STUDY/'results.json')
    traces = {n: explain(races/n/(n+'-release'),sources,result['roads'][n]['first_same_request_change'])
              for n in ('e','a')}
    assert traces == read(STUDY/'paths.json')
    selected = read(STUDY/'selection.json')
    ids = read(STUDY/'builds.json')
    if result['qualifies_for_stock']:
        from stock_gate import regressions
        stock = root/'stock'
        stock.mkdir()
        for name,entry in files['stock'].items():
            unpack(entry,stock/name)
        after = regressions(stock,sources)
        assert after == read(STUDY/'stock-results.json')
        promote = after['passed']
    else:
        promote = False
        assert selected['failed'] == [key for key,val in result['gates'].items() if not val]
    assert selected['previous'] == ids['release']['notebook'] and selected['trial'] == ids['trial']['notebook']
    assert selected['promoted'] == promote and selected['selected'] == ids['trial' if promote else 'release']['notebook']
    if promote:
        from contact_package import package
        from pair import digest
        from prepare import fetch, verified
        src = root/'practice-source.tar.gz'
        package(sources/'practice.tar.gz',src)
        assert digest(src) == selected['practice_source'] == files['practice']['sha256']
        for entry,path in [(files['practice'],src),(files['notebook'],sources/'trial.ipynb')]:
            assert entry['bytes'] == path.stat().st_size and path.read_bytes() == verified(fetch(entry['url']),entry['sha256'],path.name)
    print('Verified the original Linux race pictures, all participant responses, course scores and the release decision.')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    verify(cli.parse_args().root.resolve())
