"""Check both submission layouts and the four stock games using the frozen two-flower source."""
from argparse import ArgumentParser
from difflib import unified_diff
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]


def study(folder):
    original = json.loads((BENCH/"first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    pins = json.loads((HERE/"identity.json").read_bytes())
    builds = {key:{**pins[key], "cells":24} for key in ("release","trial")}
    (folder/"builds.json").write_text(json.dumps(builds))
    (folder/"reader.patch").symlink_to(HERE/"pair.patch")
    (folder/"first-stairs.patch").symlink_to(HERE.parent/"agent.py.patch")
    (folder/"test_flower_pair.py").symlink_to(HERE/"test_flower_pair.py")
    # The shared qualifier copies one new test module. Install the parent's six
    # tests under their original filename through its ordinary patch sequence.
    test = (HERE.parent/"test_deadline.py").read_text().splitlines(keepends=True)
    (folder/"parent-tests.patch").write_text("".join(unified_diff(
        [],test,fromfile="/dev/null",tofile="b/tests/test_deadline.py")))
    config = dict(parent=original["release"],source=original["source"],notebook=original["notebook"],
                  cases={},schedule={},test_file="test_flower_pair.py",test_counts=[695,705],
                  prerequisite_patches=["first-stairs.patch","parent-tests.patch"])
    (folder/"practice.json").write_text(json.dumps(config))


def run(root, restore=False):
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        study(folder)
        if restore:
            sys.path.insert(0,str(BENCH/"three-in-a-row"))
            from check_compatibility import check
            actual = check(root,folder,(695,705))
            if actual != json.loads((root/"comparison.json").read_bytes()):
                raise ValueError("The saved tables, notebooks or original game receipts differ")
            print(json.dumps(actual,indent=2))
        else:
            sys.path.insert(0,str(BENCH/"pictured-minefield/responsive-grid"))
            from stock import qualify
            qualify(root,folder)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--restore",action="store_true")
    args = cli.parse_args()
    run(args.root.resolve(),args.restore)
