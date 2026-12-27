"""Verify both original Ubuntu flight archives from immutable file receipts."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import Request, urlopen

from tracking import HERE, read
from verify_pairs import summarize, verify_pair


def recording(case, cache=None):
    manifest = read(HERE / "archives.json")
    name = f"ubuntu-{case}.tar.gz"
    pin = manifest["files"][name]
    if manifest["release"] != read(HERE / "candidate.json")["release"]:
        raise ValueError("Recording is from a different trial")
    if cache is None:
        url = f"https://github.com/lucronn/sdcp/releases/download/{manifest['release']}/{name}"
        with urlopen(Request(url, headers={"User-Agent": "SDCP-practice-replay"}), timeout=120) as response:
            data = response.read(pin["bytes"] + 1)
    else:
        data = (cache / name).read_bytes()
    if len(data) != pin["bytes"] or sha256(data).hexdigest() != pin["sha256"]:
        raise ValueError(f"Bad camera archive for {case}")
    return BytesIO(data)


def report(kit, selected, trial, cache=None):
    pairs = {}
    for case in ("i", "j"):
        with recording(case, cache) as archive:
            pairs[case] = verify_pair(archive, case, kit, selected, trial)
    return {"pairs": pairs, "combined": summarize(pairs)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("kit", "selected", "trial"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--cache", type=Path, help="Folder with both original ubuntu-*.tar.gz files")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    results = report(args.kit.resolve(), args.selected.resolve(), args.trial.resolve(), args.cache)
    if args.check:
        if results != read(HERE / "results.json"):
            raise ValueError("Rebuilt games differ from results.json")
        print(json.dumps(results["combined"], indent=2))
    else:
        print(json.dumps(results, indent=2, allow_nan=False))
