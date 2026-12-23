"""Install and test the faster portable notebook from the previous experimental source archive."""

import shutil
import sys
import tarfile
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path

from experiment import HEALTH, HERE, PRIOR, read
from speed_notebook import source

sys.path.insert(0, str(HEALTH / "racing-side-clearance"))
from release_package import pack_staged


def package(parent, kit, output):
    pins = read(PRIOR / "package.json")
    with parent.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pins["source"]
    output.mkdir()
    staged = output / "staged"
    with tarfile.open(parent) as archive:
        archive.extractall(staged, filter="data")
    with (staged / "agent.py").open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pins["agent"]
    earlier, ranked = source("original"), source("ranked")
    assert ranked.startswith(earlier)
    with (staged / "agent.py").open("a") as stream:
        stream.write(ranked[len(earlier) :])
    shutil.copyfile(
        HERE / "test_ranked_route.py", staged / "tests/test_ranked_route.py"
    )
    return pack_staged(
        staged, kit, output, pins, read(HERE / "speed-builds.json")["ranked"]
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("parent", "kit", "output"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    print(package(a.parent.resolve(), a.kit.resolve(), a.output.resolve()))
