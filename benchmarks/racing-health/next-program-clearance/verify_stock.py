"""Verify the three original game comparisons and both actual Kaggle-layout saves."""
import argparse
from hashlib import sha256
from pathlib import Path
import polars as pl
from courses import HERE
from pair import read
from pair import save
from qualify_stock import GAMES
from stock_outcome import compare


def verify(root, players):
    builds=read(HERE/'builds.json')
    package=read(HERE/'package.json')
    book=players/'trial.ipynb'
    assert sha256(book.read_bytes()).hexdigest()==builds['trial']['notebook']==package['notebook']
    games={}
    for name in GAMES:
        case=root/name
        result=compare(case/'players',players,name,builds=builds)
        assert result==read(case/'comparison.json')
        games[name]=result
    folder=root/'saves/saves'
    saves=read(folder/'saves.json')
    mounts=dict(flat='/kaggle/input/generalist-gaming-agent/',nested='/kaggle/input/competitions/generalist-gaming-agent/')
    assert set(saves)==set(mounts)
    for name,rec in saves.items():
        entry=read(folder/name/'entry.json')
        rows=pl.read_parquet(folder/name/'submission.parquet').to_dicts()
        assert rec['notebook']==entry['notebook_sha256']==package['notebook']
        assert entry['agent_sha256']==package['agent'] and sorted(entry['compiled_helpers'])==package['native_helpers']
        assert rec['cells']==entry['cells'] and rec['sdk']==entry['sdk_path'] and rec['sdk'].startswith(mounts[name])
        assert rows==rec['rows']==[{'game_id':'placeholder','score':0.}]
    return dict(games=games,saves=saves,stock_passes=all(r['passed'] for r in games.values()),package=package)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('players',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=verify(a.root.resolve(),a.players.resolve())
    target=HERE/'stock-results.json'
    if a.check:
        assert result==read(target)
    else:
        save(target,result)
    print('Stock comparisons passed:',result['stock_passes'])
