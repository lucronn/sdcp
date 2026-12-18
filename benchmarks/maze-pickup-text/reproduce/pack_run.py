"""Replay delivered JPEGs and reconcile both independent traces with the organizer's receipts."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
from time import perf_counter_ns


def json_file(p):
    return json.loads(p.read_bytes())


def lines(p):
    return [json.loads(s) for s in p.read_bytes().splitlines()]


def pack(project, run, output, *, participant_corrects_terrain=False):
    sys.path.insert(0, str(project))
    import agent
    import polars as pl

    receipt = json_file(run / 'practice.json')
    notebook = json_file(run / 'notebook/listening.json')['notebook_sha256']
    source = sha256((run / 'notebook/agent.py').read_bytes()).hexdigest()
    assert (notebook, source) == (receipt['notebook_sha256'], receipt['source_sha256'])
    corrects_terrain = participant_corrects_terrain or notebook == json_file(project / 'identity.json')['candidate']
    parquet = pl.read_parquet(run / 'submission.parquet').to_dicts()
    assert parquet == [receipt['gateway_row']]
    game, = json_file(run / 'gga_run_details.json')['per_game_results']
    assert game['game_id'] == 'blarglike' and game['status'] == 'ok' and game['steps'] == receipt['steps']
    rows = lines(run / 'turns.jsonl')
    timings = lines(run / 'decision-timings.jsonl')
    trace = lines(run / 'notebook/terrain.jsonl')
    turns = []
    reader = agent.DungeonReadings()
    for row, clock in zip(rows, timings, strict=True):
        frame, image_hash = row['frame'], row['image_sha256']
        assert frame == clock['frame'] and row['relay_ms'] == clock['relay_ms'] and clock['ok']
        jpeg = (run / 'pictures' / (image_hash + '.jpg')).read_bytes()
        assert len(jpeg) == row['image_bytes'] and sha256(jpeg).hexdigest() == image_hash
        cells, hud = agent.dungeon_scene(jpeg, reader)
        start = perf_counter_ns()
        resolved = reader.terrain.resolve(reader.terrain_view, cells, hud, frame, row['grid_frames'], row['previous'])
        elapsed = perf_counter_ns() - start
        changes = reader.terrain.changes
        assert (changes if corrects_terrain else []) == row.get('terrain_corrections', [])
        if row['maze_tiles'] is not None:
            assert row['maze_tiles'] == ''.join(resolved if corrects_terrain else cells) and row['hud'] == hud
        data = {k:row.get(k) for k in ('frame','seconds','image_sha256','hud','grid_frames','previous','tool','params','relay_ms')}
        turns.append(dict(**data, raw=''.join(cells), eligible=row['maze_tiles'] is not None,
                          corrections=changes, resolver_ns=elapsed))
    actual = [dict(frame=r['frame'],changes=r['corrections'],action=[r['tool'],r['params']])
              for r in turns if corrects_terrain and r['corrections']]
    assert actual == trace
    assert len(rows) == receipt['steps']
    picture = receipt['practice_score']['picture']
    assert sha256((run / picture['image']).read_bytes()).hexdigest() == picture['sha256']
    fields = ('practice_date','opening_layout','game_s','seed','steps','wall_capped_s','agent_errors',
              'refused','dropped','practice_score','gateway_row','notebook_sha256','source_sha256')
    result = dict(receipt={f: receipt[f] for f in fields}, participant=trace, parquet=parquet, turns=turns)
    output.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    print(run.name, len(turns), [(r['frame'], c['index']) for r in turns for c in r['corrections']])


if __name__ == '__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    for name in ('project', 'run', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--participant-corrects-terrain', action='store_true',
                        help='Both compared participants use the verified pickup-text reader.')
    args = parser.parse_args()
    pack(args.project, args.run, args.output, participant_corrects_terrain=args.participant_corrects_terrain)
