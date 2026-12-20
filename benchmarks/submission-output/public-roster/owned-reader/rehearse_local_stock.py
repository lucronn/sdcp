"""Run the stock public organizer on a Mac with a saved notebook on a local relay."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def kit_identity(kit):
    files = ('games.json', 'assets.sha256', 'dataset_provenance.json', 'gga/protocol.py',
             'gga/lockstep.py', 'kaggle_evaluation/core/base_gateway.py',
             'kaggle_evaluation/gga_gateway.py', 'kaggle_evaluation/gga/gga_inference_server.py')
    hashes = {name: digest(kit / name) for name in files}
    root = (kit / 'assets').resolve()
    seen = set()
    for line in (kit / 'assets.sha256').read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        asset = (root / name).resolve()
        if name in seen or not asset.is_relative_to(root) or digest(asset) != expected:
            raise ValueError(f'Asset mismatch: {name}')
        seen.add(name)
    if not seen:
        raise ValueError('Empty organizer asset manifest')
    return {**hashes, 'verified_game_assets': len(seen)}


def gateway_child(kit, share, port):
    from kaggle_evaluation.gga_gateway import GGAGateway

    gateway = GGAGateway(competition_data_folder=kit, file_share_dir=str(share))
    name, = gateway.server_names
    gateway.get_client(name).close()
    gateway._attach_client(name, port)  # The SDK's local notebook relay entry point.
    gateway.set_response_timeout_seconds(gateway.timeout_seconds)
    gateway.run()


def run(args):
    sys.path.insert(0, str(args.practice_runner.parent))
    from practice_notebook import official_dataset, wait_for_server

    work = args.output
    work.mkdir(parents=True, exist_ok=False)
    frozen = work / 'entry.ipynb'
    shutil.copyfile(args.notebook, frozen)
    selected = digest(frozen)
    if args.expected_sha256 and selected != args.expected_sha256:
        raise ValueError('Saved notebook differs from the expected selection')
    participant, gateway, shared = (work / name for name in ('participant', 'gateway', 'shared'))
    for folder in (participant, gateway, shared):
        folder.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith(('GGA_', 'KAGGLE_'))}
    env['PYTHONUNBUFFERED'] = '1'
    with official_dataset(args.data) as kit, TemporaryDirectory(prefix='gga-sdk-') as temp:
        sdk = Path(temp)
        for pkg in ('gga', 'kaggle_evaluation'):
            shutil.copytree(kit / pkg, sdk / pkg)
        write(work / 'kit.json', kit_identity(kit))
        for name in ('games.json', 'dataset_provenance.json'):
            shutil.copyfile(kit / name, work / name)
        provenance = {'notebook_sha256': selected, 'code_cells': [
            c['id'] for c in json.loads(frozen.read_bytes())['cells'] if c['cell_type'] == 'code'],
            'launcher_sha256': digest(Path(__file__)), 'practice_runner_sha256': digest(args.practice_runner)}
        if args.data.is_file():
            provenance['organizer_zip_sha256'] = digest(args.data)
        write(work / 'notebook.json', provenance)
        with (participant / 'process.log').open('w') as server_log, (gateway / 'process.log').open('w') as game_log:
            proc = subprocess.Popen([sys.executable, args.practice_runner, '--serve', frozen],
                                    cwd=participant, stdout=server_log, stderr=subprocess.STDOUT,
                                    env=dict(env, PYTHONPATH=str(sdk), GGA_ROOT=str(sdk),
                                             KAGGLE_IS_COMPETITION_RERUN='1'))
            try:
                port, identity = wait_for_server(proc, participant)
                if identity != selected:
                    raise ValueError('Listening participant loaded a different notebook')
                entry = dict(pid=proc.pid, notebook_sha256=identity, agent_sha256=digest(participant / 'agent.py'),
                             compiled_helpers=sorted(p.name for p in participant.glob('*.so')))
                write(participant / 'entry.json', entry)
                begin = time.monotonic()
                result = subprocess.run([sys.executable, Path(__file__).resolve(), '--gateway-child', kit,
                                         shared, str(port)], cwd=gateway, stdout=game_log, stderr=subprocess.STDOUT,
                                        env=dict(env, PYTHONPATH=str(kit), GGA_ROOT=str(kit), GGA_HEADLESS='1'))
                write(gateway / 'process.json', dict(exit_code=result.returncode,
                      elapsed_s=time.monotonic() - begin, schedule_overrides={}))
                result.check_returncode()
            finally:
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == '__main__':
    if sys.argv[1:2] == ['--gateway-child']:
        gateway_child(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for key in ('notebook', 'data', 'output'):
            parser.add_argument(key, type=lambda value: Path(value).resolve())
        parser.add_argument('--expected-sha256')
        parser.add_argument('--practice-runner', type=lambda value: Path(value).resolve(),
                            default=Path(__file__).resolve().with_name('practice_notebook.py'))
        run(parser.parse_args())
