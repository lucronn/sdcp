"""Compare a notebook to an opt-in recording from practice_notebook.py."""
import argparse
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from practice_compare import action, canonical
from practice_notebook import notebook_process, official_dataset, read_json, write_json


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


@contextmanager
def request_stream(folder):
    import pyarrow as pa

    with (folder / 'requests.zst').open('xb') as raw:
        # A request can carry several megabytes of repeated camera history.
        # A 64 MiB window can refer to earlier frames across request boundaries.
        encoder = shutil.which('zstd')
        if encoder is None:
            with pa.CompressedOutputStream(raw, 'zstd') as stream:
                yield stream
            return
        with subprocess.Popen([encoder, '-q', '-1', '-T1', '--long=26', '-c'],
                              stdin=subprocess.PIPE, stdout=raw) as process:
            try:
                yield process.stdin
            finally:
                process.stdin.close()
            if process.wait():
                raise OSError('Zstandard did not finish writing the practice recording')


def recording_receipt(folder, games, count):
    archive = folder / 'requests.zst'
    return dict(version=1, games=list(games), turns=count, compressed_bytes=archive.stat().st_size,
                archive_sha256=digest(archive), ledger_sha256=digest(folder / 'turns.jsonl'))


def episodes(root):
    practice = read_json(root / 'practice.json')
    runs = practice.get('episodes', [practice])
    order = practice.get('game_order', [practice.get('game')])
    if not order or order != [run['game'] for run in runs] or len(set(order)) != len(order):
        raise ValueError('Incomplete or reordered practice circuit')
    native = read_json(root / 'gga_run_details.json')['per_game_results']
    if [entry['game_id'] for entry in native] != order:
        raise ValueError('Original organizer and practice game order disagree')
    result = []
    for run, original in zip(runs, native, strict=True):
        game = run['game']
        if not game or Path(game).name != game or game in ('.', '..'):
            raise ValueError('Invalid recorded game')
        relative = Path('.') if len(order) == 1 else Path('games') / game
        if Path(run['evidence_directory']) != relative or (root / relative / 'retry').exists():
            raise ValueError('Retry history is unavailable for ordered replay')
        if (original['status'] != 'ok' or original['steps'] != run['steps']
                or original['render_stats'].get('input_timeouts') or run['agent_errors']):
            raise ValueError('Original notebook request history is incomplete')
        folder = root / relative
        stamp = run.get('request_recording', {})
        if (stamp.get('version') != 1 or stamp.get('games') != order or stamp.get('turns') != run['steps']
                or run['steps'] < 1 or run['notebook_sha256'] != practice['notebook_sha256']):
            raise ValueError('Missing or inconsistent request recording')
        if stamp != recording_receipt(folder, order, run['steps']):
            raise ValueError('Recorded file identity disagrees with the practice receipt')
        result.append((run, folder))
    return practice['notebook_sha256'], result


def turns(run, folder):
    import pyarrow as pa
    from kaggle_evaluation.core.serialization import kaggle_evaluation_proto as proto

    last = -1
    with pa.input_stream(str(folder / 'requests.zst'), compression='zstd') as stream, (folder / 'turns.jsonl').open() as ledger:
        for _ in range(run['steps']):
            line = ledger.readline()
            if not line:
                raise ValueError('Missing recorded turn')
            row = json.loads(line)
            record = row['recorded_request']
            size = record['bytes']
            if type(size) is not int or size <= 0:
                raise ValueError('Invalid recorded request length')
            wire = stream.read(size)
            if len(wire) != size or sha256(wire).hexdigest() != record['sha256']:
                raise ValueError(f'Original request bytes differ at recorded frame {row["frame"]}')
            request = proto.KaggleEvaluationRequest.FromString(wire)
            if request.name != 'predict' or len(request.args) != 1 or request.kwargs:
                raise ValueError('Expected an original organizer observation request')
            fields = request.args[0].dict_value.payload_map
            if 'observation' not in fields or 'tools' not in fields:
                raise ValueError('Missing original observation or tools')
            observation = fields['observation'].dict_value.payload_map
            if not {'frame', 'image', 'elapsed_s'}.issubset(observation):
                raise ValueError('Missing recorded frame, camera or game time')
            frame = observation['frame'].int_value
            jpeg = observation['image'].bytes_value
            if (frame <= last or frame != row['frame'] or observation['elapsed_s'].float_value != row['seconds']
                    or not jpeg or sha256(jpeg).hexdigest() != row['image_sha256']):
                raise ValueError(f'Turn order, game clock or camera differs at recorded frame {row["frame"]}')
            if row.get('agent_error'):
                raise ValueError('The original player failed on a recorded turn')
            last = frame
            yield request, row, jpeg
        if ledger.readline() or stream.read(1):
            raise ValueError('Extra ledger or request data after the last recorded turn')


def compare(runs, send, folder, report):
    with (folder / 'turns.jsonl').open('x', buffering=1) as log:
        for run, source in runs:
            for request, row, jpeg in turns(run, source):
                identity = dict(game=run['game'], frame=row['frame'], image_sha256=row['image_sha256'],
                                request_sha256=row['recorded_request']['sha256'])
                report['last_attempt'] = identity
                driver = action(row)
                other = action(send(request))
                entry = dict(**identity, driver=driver, comparison=other)
                log.write(json.dumps(entry, allow_nan=False, separators=(',', ':')) + '\n')
                if canonical(driver) != canonical(other):
                    (folder / 'difference.jpg').write_bytes(jpeg)
                    report.update(status='different_action', first_difference=entry)
                    return
                report['matched_prefix'] += 1
    report['status'] = 'matched_observations'


def replay(root, notebook, output, official):
    from kaggle_evaluation.core.relay import Client
    from kaggle_evaluation.gga_gateway import DECISION_LIMIT_S

    output.mkdir(parents=True, exist_ok=False)
    report = dict(status='incomplete', matched_prefix=0, comparison_notebook=digest(notebook))
    try:
        driver, runs = episodes(root)
        report.update(driver_notebook=driver, recorded_turns=sum(run['steps'] for run, _ in runs),
                      source_game_seconds={run['game']: run['game_s'] for run, _ in runs},
                      wall_capped_sources=[run['game'] for run, _ in runs if run.get('wall_capped_s') is not None])
        server = output / 'notebook'
        server.mkdir()
        env = dict(os.environ, KAGGLE_IS_COMPETITION_RERUN='1', GGA_ROOT=str(official), PYTHONPATH=str(official))
        command = [sys.executable, str(Path(__file__).with_name('practice_notebook.py').resolve()), '--serve', str(notebook)]
        with notebook_process(command, server, env) as (port, identity):
            if identity != report['comparison_notebook']:
                raise ValueError('Started a different notebook')
            client = Client('127.0.0.1', ports=[port])
            try:
                if client.send('predict', {'ping': True}) != {'ready': True}:
                    raise RuntimeError('Notebook failed organizer readiness')
                client.endpoint_deadline_seconds = DECISION_LIMIT_S
                compare(runs, lambda req: client.send('predict', req), output, report)
            finally:
                client.close()
    except BaseException as error:
        report.update(status='incomplete', error=f'{type(error).__name__}: {error}')
        raise
    finally:
        write_json(output / 'comparison.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recorded_game', type=Path)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--official', required=True, type=Path)
    args = parser.parse_args()
    with official_dataset(args.official.resolve()) as dataset:
        sys.path.insert(0, str(dataset))
        result = replay(args.recorded_game.resolve(), args.notebook.resolve(), args.output.resolve(), dataset)
    print(json.dumps(result, indent=2))
