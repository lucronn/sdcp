"""Compare one stock game by frame number, including its original photo and action."""
import gzip
import json
from pathlib import Path
import sys


def read_turns(path):
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    rows = [json.loads(line) for line in data.splitlines()]
    frames = {r["frame"]: r for r in rows}
    assert len(frames) == len(rows)
    return frames


def compare(earlier, revised):
    a, b = read_turns(earlier), read_turns(revised)
    shared = sorted(a.keys() & b.keys())
    return dict(shared=len(shared), earlier_only=sorted(a.keys()-b.keys()), revised_only=sorted(b.keys()-a.keys()),
                same_action=sum((a[i]["tool"], a[i]["params"]) == (b[i]["tool"], b[i]["params"]) for i in shared),
                same_camera=sum(a[i]["image_sha256"] == b[i]["image_sha256"] for i in shared))


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
