"""Replay checks that the other games still issue the earlier practice player's replies."""
from argparse import ArgumentParser
import json
from pathlib import Path

from build_player import BASE, HERE, digest, read


def compare(folder):
    baseline = read(BASE / "package.json")
    trial = read(HERE / "package.json")
    reference = read(BASE / "regression.json")
    assert trial["parent"] == baseline["source"]
    assert reference["passed"] and reference["trial"] == baseline["notebook"]
    hashes = {}
    for name, expected in reference["sha256"].items():
        sample = BASE / "controls" / f"{name}.json"
        assert digest(sample) == expected
        current = folder / sample.name
        old, new = read(sample), read(current)
        if name in ("racing", "mixed", "instructions"):
            assert old.pop("notebook") == baseline["notebook"]
            assert new.pop("notebook") == trial["notebook"]
        assert new == old, name
        hashes[name] = digest(current)
    assert set(hashes) == {"racing", "mixed", "instructions", "mazes", "nested"}
    nested = sum(game["identical"] for game in read(folder / "nested.json").values())
    assert nested == reference["second_layout"] == 897
    assert sum(reference["controls"].values()) == reference["matched"] == 24700
    return dict(selected=baseline["notebook"], trial=trial["notebook"], passed=True,
                controls=reference["controls"], matched=reference["matched"],
                second_layout=nested, sha256=hashes)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Enable assertions to check the saved reports")
    args = cli.parse_args()
    report = compare(args.folder)
    if args.check:
        assert report == read(HERE / "regression.json")
        print(report["matched"], "control decisions and", report["second_layout"], "second-layout moves")
    else:
        print(json.dumps(report, indent=2))
