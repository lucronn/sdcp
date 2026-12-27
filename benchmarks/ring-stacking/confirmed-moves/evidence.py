"""Archive the three registered games and rescore their original cameras after extraction."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from archives import add_game
from verify import CASES, verify

GAMES = (("revised-four", "four", HERE), ("original-square", "square", HERE.parent),
         ("revised-square", "square", HERE))
SQUARE = (60, 4, "2033-05-09", "ring-square-v1")


def score(folder):
    cards = {}
    for name, case, package in GAMES:
        digest = json.loads((package / "package.json").read_bytes())["notebook"]
        settings = SQUARE if case == "square" else CASES[case]
        cards[name] = verify(folder / name, case, digest, settings=settings)
    return cards


def evidence(archive, games=None):
    if games is not None:
        originals = score(games)
        with tarfile.open(archive, "x:gz", compresslevel=4) as out:
            for name in originals:
                add_game(out, name, games / name)
    with TemporaryDirectory() as temp, tarfile.open(archive) as source:
        source.extractall(temp, filter="data")
        cards = score(Path(temp))
    if games is not None and cards != originals:
        raise ValueError("The extracted game results differ from the originals")
    return cards


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--games", type=Path)
    args = cli.parse_args()
    print(json.dumps(evidence(args.archive, args.games), indent=2))
