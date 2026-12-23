"""Re-read the original three stock pairs and both organizer saves before selecting a notebook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from urllib.request import urlopen

import polars as pl

from study import HERE
from pair import read
from stock import GAMES
from stock_outcome import compare
from race_archives import unpack_archive


def verify(root, players, archives=None, download=False):
    builds = read(HERE/'builds.json')
    pins = read(HERE/'stock-archives.json')
    package = read(HERE/'package.json')
    identity = builds['trial']['notebook']
    assert identity == package['notebook'] == sha256((players/'trial.ipynb').read_bytes()).hexdigest()
    if archives or download:
        root.mkdir(parents=True, exist_ok=False)
        for case, item in pins.items():
            name = 'stock-'+case+'.tar.zst'
            source = (archives or root)/name
            if download:
                with urlopen(item['url'],timeout=120) as response, source.open('wb') as out:
                    shutil.copyfileobj(response,out)
            unpack_archive(item,source,root/case)

    stock = {}
    for case in GAMES:
        folder = root/case
        outcome = compare(folder/'players',players,case,builds=builds)
        assert outcome == read(folder/'comparison.json')
        stock[case] = outcome

    folder = root/'saves'/'saves'
    saves = read(folder/'saves.json')
    sdk = dict(flat='/kaggle/input/generalist-gaming-agent/',nested='/kaggle/input/competitions/generalist-gaming-agent/')
    assert saves.keys() == sdk.keys()
    for layout, result in saves.items():
        observed = read(folder/layout/'entry.json')
        rows = pl.read_parquet(folder/layout/'submission.parquet').to_dicts()
        assert result['notebook'] == observed['notebook_sha256'] == identity
        assert result['sdk'] == observed['sdk_path'] and observed['sdk_path'].startswith(sdk[layout])
        assert result['rows'] == rows == [dict(game_id='placeholder',score=0.)]
        assert sorted(observed['compiled_helpers']) == package['native_helpers']
        assert observed['agent_sha256'] == builds['trial']['agent'] and result['cells'] == observed['cells']

    racing = read(HERE/'results.json')
    assert all(racing['selection'].values()) == racing['qualifies_for_stock']
    passed = racing['qualifies_for_stock'] and all(row['passed'] for row in stock.values())
    return dict(selected=identity if passed else builds['release']['notebook'],
                previous=builds['release']['notebook'], source=package['source'], passed=passed,
                installed_package_tests=package['installed_tests'], racing=racing['selection'],
                stock=stock, saves=saves)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('players', type=Path)
    src = cli.add_mutually_exclusive_group()
    src.add_argument('--archives', type=Path)
    src.add_argument('--download', action='store_true')
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    output = verify(a.root.resolve(), a.players.resolve(), a.archives, a.download)
    if a.check:
        assert output == read(HERE/'qualification.json')
    else:
        (HERE/'qualification.json').write_text(json.dumps(output,indent=2)+'\n')
    print(output['selected'], output['passed'])
