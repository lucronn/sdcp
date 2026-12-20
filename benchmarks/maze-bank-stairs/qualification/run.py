"""Play the registered notebooks through the organizer and retain the first shared fork."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

SELECTED = 'f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734'
CANDIDATE = 'b42863380381db81bebf305834f90134a6deb40f9471aa4644d244c0b5ed7438'
OCTOBER, FEBRUARY, JULY, HOLDOUT = '2026-10-08', '2026-02-23', '2026-07-23', '2026-12-21'


def maze(project, kit, book, out, day, prior=None, also_compare=None):
    sys.path.insert(0, str(project))
    import practice_notebook as practice
    baselines = {}
    for directory in (prior, also_compare):
        if directory is not None:
            with (directory / 'turns.jsonl').open() as log:
                baselines[directory] = {row['frame']: row for row in map(json.loads, log)}

    class Pictures(practice.Observations):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.pending = baselines.copy()
            self.keep_until = -1
            self.preceding = None

        def record(self, log, packet, reply, elapsed_ms):
            super().record(log, packet, reply, elapsed_ms)
            frame, image = packet['frame'], packet['image']
            for directory, baseline in list(self.pending.items()):
                ref = baseline.get(frame)
                if ref is None or (reply['tool'], reply.get('params') or {}) == (ref['tool'], ref['params']):
                    continue
                if sha256(image).hexdigest() == ref['image_sha256']:
                    del self.pending[directory]
                    self.keep_until = frame + 12
                    if self.preceding:
                        old_frame, old_image = self.preceding
                        (self.folder / f'fork-{old_frame}.jpg').write_bytes(old_image)
            if frame <= self.keep_until:
                (self.folder / f'fork-{frame}.jpg').write_bytes(image)
            if self.pending:
                self.preceding = (frame, image)

    practice.Observations = Pictures
    args = argparse.Namespace(notebook=book, output=out, official=kit, games='blarglike',
                              minutes=10, practice_date=practice.practice_day(day),
                              profile_decisions=False, reuse_tool_catalog=True,
                              hash_frames=True, cave_digs=False, maze_motion=True)
    with practice.official_dataset(kit) as data:
        practice.practice(args, data)


def run_job(project, kit, work, host, slot, role, books, day=None, prior=None, profiled=False,
            expected_notebook=None, also_compare=None):
    book = books[role]
    identity = expected_notebook or (CANDIDATE if role == 'candidate' else SELECTED)
    assert sha256(book.read_bytes()).hexdigest() == identity
    out = work / slot
    receipt = work / (slot + '.job.json')
    if out.exists() or receipt.exists():
        raise FileExistsError(out)
    if day:
        cmd = [sys.executable, __file__, 'maze', project, kit, book, out, day]
        if prior:
            cmd.append(work / prior)
        if also_compare:
            cmd.extend(['--also-compare', work / also_compare])
    else:
        cmd = [sys.executable, project / 'practice_notebook.py', book, out, '--official', kit,
               '--games', 'all', '--minutes', '0.5', '--practice-date', JULY,
               '--hash-frames', '--reuse-tool-catalog']
        if profiled:
            cmd.append('--profile-decisions')
    with (work / (slot + '.log')).open('x') as log:
        start = time.monotonic_ns()
        process = subprocess.run(cmd, cwd=project, stdout=log, stderr=subprocess.STDOUT,
                                 env=dict(os.environ, LP_NUM_THREADS='1', POLARS_MAX_THREADS='1'))
        end = time.monotonic_ns()
    result = dict(host=host, slot=slot, role=role, notebook=identity,
                  date=day or JULY, start_ns=start, end_ns=end, exit=process.returncode)
    receipt.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    if not (out / 'practice.json').is_file():
        raise RuntimeError(f'No game receipt for {slot}, see {log.name}')


def series(project, kit, work, host, selected, candidate, schedule):
    work.mkdir(parents=True, exist_ok=True)
    books = dict(parent=selected,candidate=candidate)
    def job(slot, role, **kw):
        run_job(project,kit,work,host,slot,role,books,**kw)
    if schedule == 'holdout':
        job('holdout-selected','parent',day=HOLDOUT)
        job('holdout-trial','candidate',day=HOLDOUT,prior='holdout-selected')
        return
    if schedule in ('ordinary-control','profiled-control'):
        mode = schedule.removesuffix('-control')
        job(mode,'parent',profiled=mode=='profiled')
        return
    if host == 'mac':
        job('october-selected','parent',day=OCTOBER)
        job('october-trial','candidate',day=OCTOBER,prior='october-selected')
        job('february-trial','candidate',day=FEBRUARY)
        job('february-selected','parent',day=FEBRUARY,prior='february-trial')
    for mode in (('ordinary','profiled') if host == 'mac' else ('profiled','ordinary')):
        job(mode,'candidate',profiled=mode=='profiled')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    one = sub.add_parser('maze')
    for name in ('project','kit','book','out'):
        one.add_argument(name,type=Path)
    one.add_argument('day')
    one.add_argument('prior',type=Path,nargs='?')
    one.add_argument('--also-compare', type=Path)
    many = sub.add_parser('series')
    for name in ('project','kit','work'):
        many.add_argument(name,type=Path)
    many.add_argument('host',choices=('mac','linux'))
    many.add_argument('selected',type=Path)
    many.add_argument('candidate',type=Path)
    many.add_argument('schedule',choices=('study','holdout','ordinary-control','profiled-control'))
    opts = vars(parser.parse_args())
    command = opts.pop('command')
    (maze if command == 'maze' else series)(**opts)
