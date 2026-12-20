"""Run one registered ten-minute recovery game and keep its original job receipt."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
TRIAL = 'aa171faf58e4a8ae5497fd7628613d049293b83b0d0091096d074f275fb5a1e8'
PARENT = 'b42863380381db81bebf305834f90134a6deb40f9471aa4644d244c0b5ed7438'
AGENT = '7fad977cba716f9dbdeae03bc678f3951bc70b4e8e47a75ef7c29ee10db485f8'
GAMES = {'october': ('2026-10-08', 2200), 'april': ('2026-04-24', 10320)}


def play(project, official, book, work, month, prior):
    day, _ = GAMES[month]
    assert sha256(book.read_bytes()).hexdigest() == TRIAL
    reference = json.loads((prior/'practice.json').read_bytes())
    assert reference['practice_date'] == day and reference['notebook_sha256'] == PARENT
    work.mkdir(parents=True, exist_ok=True)
    game = work/month
    receipt = work/(month+'.job.json')
    if game.exists() or receipt.exists():
        raise FileExistsError(game)
    command = [sys.executable, HERE.parent/'qualification/run.py', 'maze',
               project, official, book, game, day, prior]
    with (work/(month+'.log')).open('x') as log:
        start = time.monotonic_ns()
        proc = subprocess.run(command, cwd=project, stdout=log, stderr=subprocess.STDOUT,
                              env=dict(os.environ, LP_NUM_THREADS='1', POLARS_MAX_THREADS='1'))
        end = time.monotonic_ns()
    record = dict(host='mac', slot=month, role='nearby', notebook=TRIAL,
                  date=day, start_ns=start, end_ns=end, exit=proc.returncode)
    receipt.write_text(json.dumps(record, indent=2)+'\n')
    if not (game/'practice.json').is_file():
        raise RuntimeError(f'Read {month}.log for the first attempt')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project','official','book','work'):
        parser.add_argument(name, type=Path)
    parser.add_argument('month', choices=GAMES)
    parser.add_argument('prior', type=Path)
    play(**vars(parser.parse_args()))
