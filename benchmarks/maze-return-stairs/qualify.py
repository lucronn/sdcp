"""Run the revision 50 qualification suite for the maze return patch."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys


QUALIFIER = "fea574368007aecc330d8d4b49cbcf2c2accb4b9786062ed8a6403b7a5aab54e"


def qualify(args):
    script = args.benchmarks / "round-entry/opening-timing/qualify.py"
    source = script.read_bytes()
    if sha256(source).hexdigest() != QUALIFIER:
        raise ValueError("Unexpected revision 50 qualification suite")

    # The archived suite hardcodes its patch basename and finds build.py beside
    # __file__. Bind those two paths here, retaining every check and count.
    old_name = b'"opening-timing.patch"'
    assert source.count(old_name) == 1
    suite = source.replace(old_name, b'"return.patch"')
    namespace = {"__file__": __file__, "__name__": "revision_50_qualification"}
    exec(compile(suite, str(script), "exec"), namespace)
    namespace["qualify"](args)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    for field in ("parent", "source", "kit", "benchmarks", "install", "archive", "patch", "build", "checks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    qualify(parser.parse_args())
