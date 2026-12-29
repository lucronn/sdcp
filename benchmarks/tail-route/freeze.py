"""Register two notebook identities, the browser seed draw and the checked recording tools."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from zlib import crc32


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def freeze(args):
    src = Path(__file__).resolve().parent
    checker = run_path(str(src / "compare.py"))
    ref = checker["referee"](args.benchmarks)
    ref.fixture(args.kit)
    cells = ref.module(args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py", ref.CELLS)
    books = {"parent": args.parent, "trial": args.trial}
    identities = {key: checker["identity"](book, digest(book), cells, ref) for key, book in books.items()}
    assert identities["parent"]["notebook"] == checker["PARENT"]
    assert identities["parent"]["outside_trail_sha256"] == identities["trial"]["outside_trail_sha256"]
    assert identities["parent"]["growing_trail"] != identities["trial"]["growing_trail"]
    cases = {}
    for name, game in checker["BOARDS"].items():
        salt = args.salt if name == "fresh" else "gga-v1"
        cases[name] = dict(game=game, date=ref.DATES[game], salt=salt, seed=crc32(f"{salt}:{game}".encode()),
                           seconds=600)
    plan = dict(notebooks={key: digest(book) for key, book in books.items()},
                code=identities["trial"]["code_sha256"], cases=cases,
                judge=digest(src / "compare.py"), replay=digest(src / "replay.py"),
                builder=digest(src / "build.py"), patch=digest(src / "route.patch"),
                recorder=digest(args.benchmarks / "unfamiliar-paddle/play.py"),
                practice=digest(args.source / "practice_notebook.py"),
                organizer=ref.ORGANIZER, game_asset=ref.ASSET, games=ref.GAMES)
    with args.output.open("x") as f:
        print(json.dumps(plan, indent=2), file=f)
    print(digest(args.output), cases["fresh"]["seed"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "source", "parent", "trial", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--salt", required=True)
    freeze(cli.parse_args())
