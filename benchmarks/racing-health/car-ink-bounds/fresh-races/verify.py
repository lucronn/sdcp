"""Compare the original pictures, endings, organizer rows and delivery counters of four fresh races."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image
import polars as pl


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def game(folder, expected, course):
    from motion import field_bounds
    from race_score import read_race_score, summarize_races
    p = read(folder/'practice.json')
    official, = read(folder/'gga_run_details.json')['per_game_results']
    submission, = pl.read_parquet(folder/'submission.parquet').to_dicts()
    assert p['notebook_sha256'] == expected and p['practice_seed_salt'] == 'sdcp-car-bounds-'+course
    assert p['practice_date'] == '2026-12-21' and p['seed'] == official['seed']
    assert p['game'] == official['game_id'] == submission['game_id'] == 'off_line'
    assert p['gateway_row'] == submission and p['raw_score'] == official['score']
    assert official['normalized_score'] == submission['score']
    assert p['game_s'] == official['elapsed_s']
    turns = lines(folder/'turns.jsonl')
    packets = lines(folder/'packets.jsonl')
    assert len(turns) == len(packets) == p['steps'] == official['steps']
    pictures = folder.parent/'pictures'
    if not pictures.exists():
        pictures = folder/'pictures'

    @lru_cache(maxsize=24)
    def jpeg(key):
        data = (pictures/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    bounds = field_bounds(BytesIO(jpeg(packets[0]['image'])))
    @lru_cache(maxsize=512)
    def score(key):
        with Image.open(BytesIO(jpeg(key))) as source:
            field = source.convert('RGB').crop(bounds).resize((256,256), Image.Resampling.BOX)
        return read_race_score(field)

    frames, observed, disagreements = [], [], []
    for t, packet in zip(turns,packets,strict=True):
        key = packet['image']
        assert t['frame'] == packet['frame'] and key == t['image_sha256'] and t['previous'] == packet['last_action']
        assert packet['frames'][-1][1] == key
        for _, history in packet['frames']:
            jpeg(history)
        screen, points = score(key)
        frame = t['frame']
        frames.append(frame)
        observed.append((frame,screen,points))
        if [screen,points] != [t['race_screen'],t['race_score']]:
            disagreements.append(frame)
    assert frames == sorted(set(frames))
    grid = set(range(4,1200,4))
    assert set(frames) <= grid
    missing = sorted(grid-set(frames))
    independent = summarize_races(observed)
    recorded = p['racing']
    witness = p['racing_peak_picture']
    assert witness['sha256'] == sha256((folder/'race-peak.jpg').read_bytes()).hexdigest()
    assert any(t['frame']==witness['frame'] and t['image_sha256']==witness['sha256'] for t in turns)
    expected_peak = recorded['best_visible']
    assert expected_peak == p['practice_score']['value'] == witness['score']
    corroborated = (independent['best_visible'] == expected_peak
                    and score(witness['sha256']) == (witness['screen'],expected_peak)
                    and independent['completed_scores'] == recorded['completed_scores'])
    cadence, render = official['cadence_stats'], official['render_stats']
    counters = dict(missing=len(missing),behind=cadence['behind'],dropped=official['dropped'],
                    refused=cadence['refused'],action_errors=official['action_errors'],
                    agent_errors=p['agent_errors'],input_timeouts=render['input_timeouts'],
                    unsuccessful_receipts=sum(not t['previous'].get('ok',True) for t in turns))
    return dict(notebook=expected,seed=p['seed'],salt=p['practice_seed_salt'],seconds=p['game_s'],
                status=official['status'],steps=len(turns),replies=cadence['replies'],
                missing_frames=missing,delivery=counters,finish_screen_score=observed[-1][2],
                pictured_peak=expected_peak,peak_frame=witness['frame'],peak_picture=witness['sha256'],
                endings=len(recorded['completed_scores']),ending_scores=recorded['completed_scores'],
                raw_score=official['score'],parquet_score=submission['score'],corroborated=corroborated,
                independent_score_disagreements=disagreements,opening=packets[0]['image'])


def compare(root, ids):
    result = {}
    for course in ('A','B'):
        pair = {r:game(root/(course+'-'+r),ids[r],course) for r in ('parent','candidate')}
        parent, trial = pair.values()
        assert parent['seed'] == trial['seed'] and parent['opening'] == trial['opening']
        clean = all(r['seconds']==60 and r['status']=='ok' and r['corroborated']
                    and r['replies']==len(range(4,1200,4)) and not any(r['delivery'].values())
                    for r in pair.values())
        pair['passed'] = clean and trial['pictured_peak']>=parent['pictured_peak'] and trial['endings']<=parent['endings']
        result[course] = pair
    assert result['A']['parent']['seed'] != result['B']['parent']['seed']
    return dict(courses=result,qualified=all(r['passed'] for r in result.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('benchmarks','ids','originals','result'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--record',action='store_true')
    args=cli.parse_args()
    sys.path[:0]=[str(args.benchmarks/'racing-health/paired-arrows'),str(args.benchmarks/'racing-health/visible-cap')]
    with TemporaryDirectory() as tmp:
        root=args.originals
        if root.is_file():
            with tarfile.open(root) as tar:
                tar.extractall(tmp,filter='data')
            root=Path(tmp)
        outcome=compare(root,read(args.ids))
    if args.record:
        args.result.write_text(json.dumps(outcome,indent=2)+'\n')
    else:
        assert read(args.result)==outcome
    print(json.dumps(outcome,indent=2))
