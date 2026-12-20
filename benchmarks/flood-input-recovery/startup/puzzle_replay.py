"""Replay both participants separately against all eight captured Flood games."""

import json
from pathlib import Path
import subprocess
import sys


def series(here, prior, sdk, parent, trial):
    ids = json.loads((here / "identity.json").read_bytes())
    expected = json.loads((prior / "mac-replays.json").read_bytes())
    result = {}
    for role, book in [("parent", parent), ("candidate", trial)]:
        args = [
            sys.executable,
            __file__,
            "one",
            str(prior),
            str(sdk),
            str(book),
            role,
            ids[role],
        ]
        result.update(json.loads(subprocess.check_output(args)))
    assert result == expected
    return result


if __name__ == "__main__":
    if sys.argv[1] == "one":
        prior, sdk, book = map(Path, sys.argv[2:5])
        sys.path.insert(0, str(prior.resolve()))
        from replay import replay

        result = replay(sdk, book, sys.argv[5], notebook_sha=sys.argv[6])
    else:
        result = series(*map(Path, sys.argv[1:]))
    print(json.dumps(result, indent=2, sort_keys=True))
