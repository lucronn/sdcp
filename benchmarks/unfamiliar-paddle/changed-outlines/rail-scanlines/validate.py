"""Verify court cameras, stock controls, timing medians, asset identities and selection checks."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from build import BENCHMARKS, HERE
from fresh_games import receipts
from measure_players import CASES, LANES


def read(path):
    return json.loads(path.read_bytes())


def unpack(archive, folder):
    folder.mkdir()
    with tarfile.open(archive) as packed:
        packed.extractall(folder, filter='data')


def timing_checks(timing, evidence):
    expected_order = [list(LANES[i % 3:] + LANES[:i % 3]) for i in range(7)]
    assert timing['order'] == expected_order
    for name in CASES:
        case, saved = timing['cases'][name], evidence[name]
        assert len(saved['actions']) == case['actions'] == 149
        assert len(saved['bands']) == case['bands'] and bool(case['bands']) == (name != 'trial-mouse')
        assert sum(len(b['edges']) for b in saved['bands']) == case['centers']
        assert all(len(band['sha256']) == 64 and 3 <= band['width'] <= 4096 for band in saved['bands'])
        assert all(len(case['samples_ms'][lane]) == 7 for lane in LANES)
        times = {lane: median(case['samples_ms'][lane]) for lane in LANES}
        assert times == case['medians_ms']
        assert case['savings'] == {lane: 1-times['trial']/times[lane] for lane in ('selected','previous')}
    courts = timing['cases']
    return (all(courts[name]['savings']['selected'] >= .10 for name in ('trial-a','trial-b'))
            and courts['trial-a']['savings']['previous'] >= .10)


def stock_result(previous, current, trial_book, host):
    grading = run_path(str(BENCHMARKS/'submission-output/public-roster/hosted-linux/qualification.py'))
    pins = read(HERE/'builds.json')
    before = grading['read_circuit'](previous, pins['selected']['notebook'])
    after = grading['read_circuit'](current/'current', pins['trial']['notebook'])
    result = dict(games=grading['compare_circuits'](before, after))
    if host == 'ubuntu':
        result['saves'] = grading['verify_saves'](current/'saves', pins['trial'], trial_book,
                                                  read(HERE/'package.json')['native_helpers'])
    return result


def returned_controls(folder, host_data, log):
    saved = read(HERE/'kaggle.json')
    hosted = saved['save']
    pkg = read(HERE/'package.json')
    assert (hosted['status'] == 'COMPLETE' and hosted['is_private'] and not hosted['enable_internet']
            and not hosted['enable_gpu'] and not hosted['enable_tpu'])
    assert hosted['release_notebook'] == pkg['notebook'] and hosted['source_cells'] == 26
    assert hosted['competition_sources'] == ['generalist-gaming-agent']
    assert hosted['output']['rows'] == [{'game_id':'placeholder','score':0.0}]
    assert hosted['compiled_helpers_in_output'] == pkg['native_helpers']
    for game in ('court_a','court_b'):
        record = folder/(game+'-trial')
        rows = [json.loads(line) for line in (record/'turns.jsonl').read_bytes().splitlines()]
        contexts = [json.loads(line) for line in (record/'camera-requests.jsonl').read_bytes().splitlines()]
        replay = saved['replays'][game]
        assert replay['notebook'] == hosted['returned_sha256']
        assert replay['status'] == 'matched' and replay['matching_controls'] == len(rows)
        assert host_data['games'][game]['runs']['trial']['replies'] == len(rows)
        for turn, ctx, restored in zip(rows, contexts, log[game], strict=True):
            assert turn['frame'] == ctx['frame'] == restored['frame']
            assert ctx['wire_sha256'] == restored['request'] and turn['image_sha256'] == restored['image']
            assert restored['matches'] and restored['replay'] == restored['recorded'] == [turn['tool'], turn['params']]


def verify(assets, previous_stock):
    pins = read(HERE/'archives.json')
    for name, record in pins.items():
        data = (assets/name).read_bytes()
        assert len(data) == record['bytes'] and sha256(data).hexdigest() == record['sha256'], name
    package = read(HERE/'package.json')
    assert pins['sdcp-contest.ipynb']['sha256'] == package['notebook']
    assert pins['practice-source.tar.gz']['sha256'] == package['source']
    baseline = read(BENCHMARKS/'crate-pushing/covered-target/archives.json')['stock-comparisons.tar.gz']
    assert sha256(previous_stock.read_bytes()).hexdigest() == baseline['sha256']
    with TemporaryDirectory() as temp:
        root = Path(temp)
        unpack(previous_stock, root/'baseline')
        checks = {}
        first_evidence = None
        for host in ('mac','ubuntu'):
            bands = json.loads(gzip.decompress((assets/(host+'-bands.json.gz')).read_bytes()))
            timed = timing_checks(read(HERE/('timing-'+host+'.json')), bands)
            if first_evidence is None:
                first_evidence = bands
            else:
                assert bands == first_evidence
            directory = root/(host+'-courts')
            unpack(assets/(host+'-courts.tar.gz'), directory)
            live = receipts(directory)
            assert live == read(HERE/('fresh-'+host+'.json'))
            if host == 'mac':
                logs = json.loads(gzip.decompress((assets/'kaggle-controls.json.gz').read_bytes()))
                returned_controls(directory, live, logs)
            std = root/(host+'-stock')
            unpack(assets/(host+'-stock.tar.gz'), std)
            stock = stock_result(root/'baseline'/host/'current', std, assets/'sdcp-contest.ipynb', host)
            assert stock == read(HERE/('stock-'+host+'.json'))
            checks[host] = dict(cpu_target=timed, fresh=all(r['passed'] for r in live['games'].values()),
                                stock=all(r['qualifies'] for r in stock['games'].values()))
        return dict(hosts=checks, eligible=all(all(values.values()) for values in checks.values()))


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('assets',type=Path)
    parser.add_argument('previous_stock',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.assets,args.previous_stock),indent=2))
