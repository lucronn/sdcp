"""Rebuild the challenger on Ubuntu from its public parent and retain every game."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from games import BENCH, HERE, games, read
from package import build


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    root = cli.parse_args().root.resolve()
    root.mkdir(parents=True)
    stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    pins = read(HERE/"builds.json")
    parent, selected, trial = (root / name for name in ("parent","selected","candidate"))
    stage(parent, notebook_release=pins["parent"], keep_source_archive=True)
    stage(selected, notebook_release=pins["selected"])
    build(parent/"practice-source.tar.gz", parent/"kit", trial)
    play_root = root/"games"
    games(play_root, parent/"kit", parent, selected/"sdcp-contest.ipynb", trial)
    public = root/"evidence"
    public.mkdir()
    archive = run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"]
    description = archive(play_root/"records", public/"ubuntu-games.tar.gz")
    (public/"archive.json").write_text(json.dumps(description,indent=2)+"\n")
