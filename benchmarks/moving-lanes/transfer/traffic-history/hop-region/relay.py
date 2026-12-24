"""Read request-to-reply times from the unmodified first-attempt organizer receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


def compare(root):
    reports = {}
    for role in ('release', 'trial'):
        log = (root / 'cameras' / role / 'turns.jsonl').read_bytes()
        turns = [json.loads(line) for line in log.splitlines()]
        assert [t['frame'] for t in turns] == list(range(4, 900, 4))
        ms = [t['relay_ms'] for t in turns]
        assert all(t >= 0 for t in ms)
        reports[role] = dict(turns=len(ms), turns_sha256=sha256(log).hexdigest(), median_ms=float(np.median(ms)),
                             p95_ms=float(np.percentile(ms, 95)), p99_ms=float(np.percentile(ms, 99)))
    return reports


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mac', type=Path)
    parser.add_argument('ubuntu', type=Path)
    args = parser.parse_args()
    print(json.dumps({host:compare(getattr(args,host)) for host in ('mac','ubuntu')},indent=2))
