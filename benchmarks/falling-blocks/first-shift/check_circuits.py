"""Compare the returned Mac participant with its predecessor and both Ubuntu runs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from check_linux import HERE, SELECTED, compare, read, verify as verify_linux
from check_entry import mac


def verify(cache):
    linux = verify_linux(cache)
    assert linux == read(HERE / "ubuntu.json")
    selection = read(HERE / "selection.json")
    previous = read(SELECTED / "selection.json")
    assert selection["previous"] == previous["release"]
    assert selection["kaggle_version"] == read(HERE / "hosted.json")["version"]
    assert selection["notebook"] == read(HERE / "candidate.json")["notebook"]
    reference = mac(cache, SELECTED, SELECTED / "mac-entry-archive.json")
    returned = mac(cache, HERE, HERE / "mac-entry-archive.json")
    pair = compare(reference, returned)
    return dict(mac=pair, ubuntu_sha256=sha256((HERE / "ubuntu.json").read_bytes()).hexdigest(),
                passed=pair["passed"] and linux["passed"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=HERE)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = cli.parse_args()
    report = verify(args.cache)
    if args.check:
        assert report == read(HERE / "entry.json") and report["passed"]
        print("Both hosts matched the previous selection")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
