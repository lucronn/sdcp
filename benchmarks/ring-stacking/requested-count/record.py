"""Record the first attempts through the ordinary organizer with the game name withheld."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BASE = BENCH / "racing-health/visible-bottom"
sys.path.insert(0, str(HERE.parent))

from archives import add_game
from stage import GOAL, SDK, stage


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


CASES = read(HERE / "cases.json")
BOOKS = {"selected": read(BASE / "package.json"), "trial": read(HERE / "package.json")}


def prepare(root):
    base = root / "selected"
    prepare_base = run_path(str(SDK.with_name("prepare.py")))["stage"]
    prepare_base(base, notebook_release=read(BASE / "selection.json"), keep_source_archive=True)
    trial = root / "build"
    build = run_path(str(HERE / "build.py"))["build"]
    package = build(base / "practice-source.tar.gz", base / "kit", trial)
    if package != BOOKS["trial"]:
        raise ValueError("Rebuilt trial differs from the registered package")
    return base / "kit", base / "source", base / "sdcp-contest.ipynb", trial / "sdcp-contest.ipynb"


def archive_game(folder, dest):
    # Keep an original failed run if collection fails, including the local notebook logs.
    with tarfile.open(dest, "x:gz", compresslevel=4) as bundle:
        add_game(bundle, "game", folder)
    with tarfile.open(dest, "r:gz") as bundle:
        for member in bundle:
            original = folder / Path(member.name).relative_to("game")
            if bundle.extractfile(member).read() != original.read_bytes():
                raise ValueError(f"Recording differs at {member.name}")


def play(root, case, kit, reader, selected, trial):
    play_pair(root, case, kit, reader, {"selected": selected, "trial": trial}, CASES[case], BOOKS)


def play_pair(root, case, kit, reader, books, spec, pins):
    out = root / "evidence"
    out.mkdir(exist_ok=True, parents=True)
    for name, checksum in read(SDK)["files"].items():
        if digest(kit / name) != checksum:
            raise ValueError(f"Organizer file changed: {name}")
    if digest(reader / "practice_notebook.py") != "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8":
        raise ValueError("Unexpected player launcher")
    game_kit = root / ("kit-" + case)
    stage(kit, root / "upstream.tgz", game_kit, "four")
    manifest = read(game_kit / "games.json")
    manifest["default_viewport"] = spec["viewport"]
    manifest["default_minutes"] = spec["seconds"] / 60
    manifest["games"]["board"]["description"] = spec["setup"] + " " + GOAL
    save(game_kit / "games.json", manifest)
    save(out / (case + "-game.json"), manifest)

    for role in spec["order"]:
        book = books[role]
        name = role + "-" + case
        if digest(book) != pins[role]["notebook"]:
            raise ValueError("Notebook mismatch for " + role)
        with TemporaryDirectory(dir=root) as temp:
            folder = Path(temp) / name
            log = out / (name + ".log")
            command = [
                sys.executable, "-B", BENCH / "unfamiliar-paddle/play.py", reader, game_kit,
                book, folder, "board", "--day", spec["day"], "--seed-salt", spec["salt"],
                "--minutes", str(spec["seconds"] / 60),
            ]
            try:
                with log.open("x") as stream:
                    subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True)
                run = read(folder / "practice.json")
                assert run["notebook_sha256"] == digest(book)
                archive = out / (name + ".tar.gz")
                archive_game(folder, archive)
            except Exception:
                if folder.exists():
                    folder.rename(out / (name + "-failed"))
                if log.exists():
                    print(log.read_text()[-1200:])
                raise
        print(name, run["steps"], digest(archive), flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("cases", nargs="+", choices=CASES)
    cli.add_argument("--local", type=Path, nargs=4, metavar=("KIT", "READER", "SELECTED", "TRIAL"))
    args = cli.parse_args()
    root = args.root.resolve()
    paths = [p.resolve() for p in args.local] if args.local else prepare(root)
    for case in args.cases:
        play(root, case, *paths)
