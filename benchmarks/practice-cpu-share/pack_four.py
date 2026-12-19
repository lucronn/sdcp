"""Keep the original four-game pictures, output and per-turn timestamps."""

import gzip
import json
import subprocess
import sys
from pathlib import Path


def pack(run, output, packer, identity):
    subprocess.run(
        [sys.executable, str(packer), str(run), str(output), "--identities", str(identity)], check=True
    )
    practice = json.loads((run / "practice.json").read_bytes())
    clocks = {}
    for game in practice["episodes"]:
        path = run / game["evidence_directory"] / "decision-timings.jsonl"
        clocks[game["game"]] = [json.loads(line) for line in path.read_bytes().splitlines()]
    data = json.dumps(clocks, separators=(",", ":")).encode()
    (output / "clocks.json.gz").write_bytes(gzip.compress(data, mtime=0))


if __name__ == "__main__":
    pack(*(Path(s).resolve() for s in sys.argv[1:]))
