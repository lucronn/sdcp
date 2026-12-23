"""Verify the release archive checksums and reproduce the published road and stock totals."""
import argparse
from hashlib import file_digest
from pathlib import Path
import sys

from report import HEALTH, HERE, measure, read
from stock import measure as measure_stock

sys.path.insert(0, str(HEALTH / 'visible-lookahead'))
from race_archives import unpack_archive


def qualification(roads, stock, study=HERE.parent, *, installed_tests=752):
    builds = read(study / 'builds.json')
    package = read(study / 'package.json')
    archived = read(study / 'other-games.json')
    gates = {
        'fresh_roads': roads['fresh']['passed'],
        'familiar_controls': roads['controls']['passed'],
        'mac_organizer_circuit': all(game['controls'] == game['decision_pictures'] == game['per_driver_replies'] == 149
                                     for game in stock['mac'].values()) and len(stock['mac']) == 4,
        'ubuntu_stock_pairs': len(stock['ubuntu']) == 3 and all(r['passed'] for r in stock['ubuntu'].values()),
        'both_save_layouts': set(stock['saves']) == {'flat','nested'} and all(
            s['notebook'] == package['notebook'] and s['rows'] == [{'game_id':'placeholder','score':0.0}]
            for s in stock['saves'].values()),
        'other_recorded_games': archived['candidate'] == package['notebook'] and
                                sum(x['matching'] for x in archived['games'].values()) == 746,
        'tested_package': builds['trial']['notebook'] == package['notebook'] and
                          builds['trial']['agent'] == package['agent'] and package['installed_tests'] == installed_tests
                          and len(package['native_helpers']) == 6,
    }
    return dict(checks=gates, eligible=all(gates.values()), candidate=builds['trial']['notebook'],
                previous=builds['release']['notebook'])


def restore_archives(downloads, output, manifest):
    output.mkdir()
    for group, entries in manifest['groups'].items():
        folder = output / group
        folder.mkdir()
        for name, item in entries.items():
            unpack_archive(item, downloads / item['asset'], folder / name)
    if 'mac' in manifest:
        mac = manifest['mac']
        unpack_archive(mac, downloads / mac['asset'], output / 'mac')
        for role in ('release','trial'):
            (output / 'mac' / f'mac-{role}').rename(output / f'mac-{role}')
    for item in manifest['package'].values():
        path = downloads / item['asset']
        with path.open('rb') as stream:
            assert path.stat().st_size == item['bytes'] and file_digest(stream,'sha256').hexdigest() == item['sha256']


def verify(downloads, output):
    manifest = read(HERE / 'archives.json')
    restore_archives(downloads, output, manifest)
    repeat = output / 'repeat' if manifest['groups'].get('repeat') else None
    roads = measure(output / 'roads', repeat)
    stock = measure_stock(output)
    assert roads == read(HERE / 'results.json') and stock == read(HERE / 'stock.json')
    assert qualification(roads, stock) == read(HERE / 'qualification.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('downloads', type=Path)
    parser.add_argument('new_output', type=Path)
    args = parser.parse_args()
    verify(args.downloads, args.new_output)
    print('The native archive checksums, both road groups, stock games and notebook saves matched.')
