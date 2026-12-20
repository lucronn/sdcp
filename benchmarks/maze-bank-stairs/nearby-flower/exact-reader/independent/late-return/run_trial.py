"""Run the frozen three-minute trial. Extra JPEGs are saved by the evidence worker."""
from argparse import Namespace
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import practice_notebook as practice


def run(book, official, output, baseline):
    assert sha256(book.read_bytes()).hexdigest() == 'd75ba46360e9e25acdd80a11180e87db208ee033048ff905ecc7fd5159ca6ddd'
    prior = {row['frame']:row for row in map(json.loads, baseline.read_text().splitlines())}
    class Pictures(practice.Observations):
        first_change = None
        previous_jpeg = None

        def record(self, log, packet, reply, elapsed_ms):
            super().record(log, packet, reply, elapsed_ms)
            frame = packet['frame']
            picture = packet['image']
            before = prior.get(frame)
            if (self.first_change is None and before
                    and (before['tool'], before['params']) != (reply.get('tool'), reply.get('params') or {})
                    and before['image_sha256'] == sha256(picture).hexdigest()):
                self.first_change = frame
                if self.previous_jpeg:
                    old_frame, old_jpeg = self.previous_jpeg
                    (self.folder / f'branch-{old_frame}.jpg').write_bytes(old_jpeg)
            if 1944 <= frame <= 2052 or self.first_change is not None and frame in (self.first_change, self.first_change+4):
                (self.folder / f'branch-{frame}.jpg').write_bytes(picture)
            self.previous_jpeg = frame, picture

    practice.Observations = Pictures
    job = dict(notebook=sha256(book.read_bytes()).hexdigest(), start_ns=time.monotonic_ns())
    path = output.with_suffix('.job.json')
    assert not path.exists() and not output.exists()
    path.write_text(json.dumps(job))
    try:
        opts = Namespace(notebook=book, output=output, games='blarglike', minutes=3,
                         practice_date=date(2026,11,11), reuse_tool_catalog=True, maze_motion=True, hash_frames=True)
        with practice.official_dataset(official) as data:
            practice.practice(opts, data)
    except BaseException:
        job['exit'] = 1
        raise
    else:
        job['exit'] = 0
    finally:
        job['end_ns'] = time.monotonic_ns()
        path.write_text(json.dumps(job, indent=2)+'\n')


if __name__ == '__main__':
    run(*(Path(v).resolve() for v in sys.argv[1:]))
