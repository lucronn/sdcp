"""Rebuild the drivers and reproduce the registered scorecard from original recordings."""
import argparse
from pathlib import Path
from pair import HERE, PAIRS, build, read
from score import measure
from encounter import explain
from run import unpack


def verify(root):
    root.mkdir(parents=True)
    sources=root/'sources';build(sources)
    files=read(HERE/'archive.json')
    originals=root/'races';originals.mkdir()
    for name in PAIRS:
        unpack(files['races'][name],originals/name)
    result=measure(originals,sources)
    assert result==read(HERE/'results.json')
    first=result['roads']['e']['first_same_request_change']
    assert explain(originals/'e/e-release',sources/'trial',sources/'kit',first['frame'],first['trial'])==read(HERE/'encounter.json')
    refill=result['roads']['a']['first_same_request_change']
    assert explain(originals/'a/a-release',sources/'trial',sources/'kit',refill['frame'],refill['trial'])==read(HERE/'refill-encounter.json')
    selection=read(HERE/'selection.json')
    assert not result['qualifies_for_stock']
    assert not selection['promoted'] and selection['selected']==read(HERE/'builds.json')['release']['notebook']
    print('Reproduced five pairs from the public archive and both packaged entrants.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('root',type=Path)
    verify(cli.parse_args().root.resolve())
