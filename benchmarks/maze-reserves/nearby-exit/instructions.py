"""Check this trial against all six task descriptions from the selected release."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1] / "ring-stacking/brief"
sys.path.insert(0, str(PARENT))
from verify_pairs import replay_trial, read, digest


def instructions(book, reader, kit, recordings, package=HERE / "package.json"):
    reference = read(PARENT / "results.json")
    assert reference["trial"] == read(PARENT / "package.json")["notebook"]
    assert digest(reader / "practice_notebook.py") == read(PARENT / "returned-controls.json")["reader"]
    identity = digest(book)
    assert identity == read(package)["notebook"]
    sys.path[:0] = [str(kit), str(reader)]
    games = {}
    for host, pin in read(PARENT / "archives.json")["games"].items():
        path = recordings / pin["name"]
        assert digest(path) == pin["sha256"]
        with ZipFile(path) as bundle:
            for name, pair in reference["hosts"][host].items():
                with TemporaryDirectory() as folder:
                    archive = Path(folder) / "game.tar.gz"
                    archive.write_bytes(bundle.read(f"trial-{name}.tar.gz"))
                    result = replay_trial(archive, pair["trial"], book, reader, kit)
                    assert result == pair["returned"]
                    games[f"{host}-{name}"] = result
    return dict(notebook=identity, matched=sum(v["verified"] for v in games.values()), games=games)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("book", "reader", "kit", "recordings"):
        parser.add_argument(option, type=lambda s: Path(s).resolve())
    parser.add_argument("--package", type=Path, default=HERE / "package.json")
    print(json.dumps(instructions(**vars(parser.parse_args())), indent=2))
