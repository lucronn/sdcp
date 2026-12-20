"""Run the selected notebook through the public Kaggle SDK on a Debian Linux guest.

python3 rehearse.py NOTEBOOK PUBLIC_DATA VENV PLAYWRIGHT_BROWSERS NEW_OUTPUT
Requires bubblewrap with user and network namespaces. The game uses a headless browser.
Add --public-roster to use the organizer's default games, order and durations.
Use --roster-minutes N to run the same games and order for N minutes each.
Use --game GAME --minutes N for a single public game. --gateway-disk-temp
places only the gateway's temporary files in a private directory on the output disk.
"""

import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cells():
    from IPython.core.interactiveshell import InteractiveShell

    entry = Path('/entry.ipynb')
    cells = [c for c in json.loads(entry.read_text())['cells'] if c['cell_type'] == 'code']
    roots = list(Path('/kaggle/input').rglob('gga_inference_server.py'))
    if len(roots) != 1 or list(Path('/kaggle/input').rglob('games.json')):
        raise RuntimeError('Expected one participant SDK and no game registry')
    shell = InteractiveShell.instance()
    for i, cell in enumerate(cells, start=1):
        if i == len(cells):
            info = dict(notebook_sha256=digest(entry), agent_sha256=digest(Path('agent.py')),
                        cells=len(cells), sdk_path=str(roots[0]),
                        compiled_helpers=sorted(p.name for p in Path('.').glob('*.so')))
            Path('entry.json').write_text(json.dumps(info, indent=2) + '\n')
        shell.run_cell(''.join(cell['source'])).raise_error()


def container(args, work, mount, *, gateway=False, rerun=False, gateway_tmp=None):
    code = Path(__file__).resolve()
    temp_mount = ['--bind', gateway_tmp, '/tmp'] if gateway and gateway_tmp is not None else ['--tmpfs', '/tmp']
    cmd = ['bwrap', '--die-with-parent', '--unshare-pid', '--clearenv',
           '--ro-bind', '/usr', '/usr', '--proc', '/proc', '--dev', '/dev',
           *temp_mount, '--dir', '/etc', '--dir', '/dev/shm',
           '--setenv', 'PATH', '/opt/venv/bin:/usr/bin:/bin', '--setenv', 'HOME', '/tmp',
           '--setenv', 'LANG', 'C.UTF-8', '--setenv', 'PYTHONUNBUFFERED', '1',
           '--setenv', 'PYTHONDONTWRITEBYTECODE', '1',
           '--ro-bind', args.venv, '/opt/venv', '--ro-bind', args.output/'hosts', '/etc/hosts']
    for path in ('bin', 'sbin', 'lib', 'lib64'):
        if Path('/usr', path).exists():
            cmd.extend(('--symlink', f'usr/{path}', '/' + path))
    for path in ('/etc/nsswitch.conf', '/etc/ld.so.cache', '/etc/alternatives', '/etc/fonts', '/etc/localtime',
                 '/etc/passwd', '/etc/group', '/sys/devices/system/cpu'):
        if Path(path).exists():
            cmd.extend(('--ro-bind', path, path))
    cmd.extend(('--bind', work, '/kaggle/working', '--chdir', '/kaggle/working',
                '--bind', args.output/'shared', '/kaggle/shared'))
    if rerun:
        cmd.extend(('--setenv', 'KAGGLE_IS_COMPETITION_RERUN', '1'))
    if gateway:
        cmd.extend(('--ro-bind', args.data, mount, '--ro-bind', args.browsers, '/opt/browsers',
                    '--setenv', 'PLAYWRIGHT_BROWSERS_PATH', '/opt/browsers',
                    '--setenv', 'PYTHONPATH', mount, '--setenv', 'GGA_HEADLESS', '1'))
        roster_minutes = getattr(args, 'roster_minutes', None)
        if roster_minutes is not None:
            cmd.extend(('--setenv', 'GGA_MINUTES', str(roster_minutes)))
        elif not args.public_roster:
            game = getattr(args, 'game', None) or 'off_line'
            minutes = getattr(args, 'minutes', None)
            cmd.extend(('--setenv', 'GGA_GAMES', game, '--setenv', 'GGA_MINUTES',
                        str(0.5 if minutes is None else minutes)))
        cmd.extend(('--', '/opt/venv/bin/python', '-m', 'kaggle_evaluation.gga_gateway'))
    else:
        for package in ('gga', 'kaggle_evaluation'):
            cmd.extend(('--ro-bind', args.data/package, mount/package))
        cmd.extend(('--ro-bind', args.notebook, '/entry.ipynb', '--ro-bind', code, '/rehearse.py',
                    '--', '/opt/venv/bin/python', '/rehearse.py', '--cells'))
    return list(map(str, cmd))


@contextmanager
def participant(cmd, folder):
    with (folder/'process.log').open('w') as log:
        with subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT) as proc:
            try:
                start = time.monotonic()
                while time.monotonic() - start < 75:
                    if proc.poll() is not None:
                        raise RuntimeError(f'Participant exited before listening. See {log.name}')
                    try:
                        with socket.create_connection(('127.0.0.1', 50051), timeout=.3):
                            break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise TimeoutError('Participant did not open the organizer relay port')
                yield
            finally:
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()


def run_logged(cmd, folder, timeout):
    with (folder/'process.log').open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=timeout)


def play(args):
    base = Path('/kaggle/input')
    nested = base/'competitions/generalist-gaming-agent'
    for name, mount in [('save-competition', nested), ('save-dataset', base/'generalist-gaming-agent')]:
        work = args.output/name
        work.mkdir()
        run_logged(container(args, work, mount), work, 90)
    server, gateway = args.output/'participant', args.output/'gateway'
    server.mkdir()
    gateway.mkdir()
    with participant(container(args, server, nested, rerun=True), server):
        custom_episode = (args.game is not None or args.minutes is not None
                          or getattr(args, 'roster_minutes', None) is not None)
        timeout = None if args.public_roster or custom_episode else 165
        scratch = TemporaryDirectory(prefix='gateway-tmp-', dir=args.output) if args.gateway_disk_temp else nullcontext()
        with scratch as temporary:
            cmd = container(args, gateway, nested, gateway=True, rerun=True, gateway_tmp=temporary)
            run_logged(cmd, gateway, timeout)
    result = json.loads((gateway/'result.json').read_text())
    if result.get('Succeeded') is not True:
        raise RuntimeError(f'Public gateway failed: {result}')
    if (server/'submission.parquet').exists():
        raise RuntimeError('Rerun participant unexpectedly wrote a submission')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--isolated', action='store_true')
    parser.add_argument('--public-roster', action='store_true',
                        help="Use the stock gateway's game selection and episode lengths.")
    parser.add_argument('--roster-minutes', type=float,
                        help='Play every organizer game for this many minutes each.')
    parser.add_argument('--game', help='Public game to rehearse alone (default: off_line).')
    parser.add_argument('--minutes', type=float, help='Length of a single game (default: 0.5).')
    parser.add_argument('--gateway-disk-temp', action='store_true',
                        help="Use a new private directory on the output disk for the gateway's /tmp.")
    for name in ('notebook', 'data', 'venv', 'browsers', 'output'):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if args.roster_minutes is not None:
        if args.public_roster or args.game is not None or args.minutes is not None:
            parser.error('--roster-minutes cannot be combined with --public-roster, --game or --minutes')
        if not math.isfinite(args.roster_minutes) or args.roster_minutes <= 0:
            parser.error('--roster-minutes must be finite and positive')
    if args.public_roster and (args.game is not None or args.minutes is not None):
        parser.error('--public-roster takes its games and durations from the organizer')
    if args.minutes is not None and (not math.isfinite(args.minutes) or args.minutes <= 0):
        parser.error('--minutes must be finite and positive')
    if args.game is not None and args.game not in json.loads((args.data/'games.json').read_bytes())['games']:
        parser.error('Choose a game listed in the public organizer registry')
    if args.isolated:
        play(args)
        return
    args.output.mkdir(parents=True)
    (args.output/'shared').mkdir()
    (args.output/'hosts').write_text('127.0.0.1 localhost inference_server gateway\n')
    cmd = ['bwrap', '--die-with-parent', '--unshare-net', '--unshare-pid', '--ro-bind', '/', '/',
           '--proc', '/proc', '--dev', '/dev', '--bind', args.output, args.output, '--',
           sys.executable, Path(__file__).resolve(), '--isolated']
    if args.public_roster:
        cmd.append('--public-roster')
    if args.roster_minutes is not None:
        cmd.extend(('--roster-minutes', str(args.roster_minutes)))
    if args.game is not None:
        cmd.extend(('--game', args.game))
    if args.minutes is not None:
        cmd.extend(('--minutes', str(args.minutes)))
    if args.gateway_disk_temp:
        cmd.append('--gateway-disk-temp')
    cmd.extend((args.notebook, args.data, args.venv, args.browsers, args.output))
    subprocess.run(cmd, check=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--cells']:
        run_cells()
    else:
        main()
