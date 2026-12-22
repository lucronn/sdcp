"""Rebuild the notebooks and verify the measurements from the public release assets."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from capture import HERE, IDS, build, digest, read
from package_trial import package
from run import unpack
from prepare import fetch, verified


def download(entry):
    data = verified(fetch(entry["url"]), entry["sha256"], entry["url"].rsplit("/", 1)[-1])
    assert len(data) == entry["bytes"]
    return data


def verify(root):
    root.mkdir(parents=True)
    sources = root/"sources"
    build(sources)
    manifest = read(HERE/"archive.json")
    games = root/"games"
    games.mkdir()
    for case in ("cpu","fresh","stock"):
        unpack(manifest["games"][case], games/case)
    subprocess.run([sys.executable, HERE/"score_results.py", games, HERE/"results.json"], check=True)
    result, selected = read(HERE/"results.json"), read(HERE/"selection.json")
    assert selected["promoted"] == result["passed"]
    role = "trial" if selected["promoted"] else "release"
    assert selected["selected"] == IDS[role]["notebook"]
    saves = json.loads(download(manifest["saves"]))
    assert set(saves) == {"nested","flat"}
    assert all(row["notebook"] == IDS["trial"]["notebook"] and row["cells"] == 21 and
               row["rows"] == [{"game_id":"placeholder","score":0.0}] for row in saves.values())
    if selected["promoted"]:
        bundle = root/"practice-source.tar.gz"
        package(sources/"practice.tar.gz", sources/"trial", bundle)
        assert digest(bundle) == selected["practice_source"]
        assert download(manifest["practice"]) == bundle.read_bytes()
        assert download(manifest["notebook"]) == (sources/"trial.ipynb").read_bytes()
    print("Verified published inputs, all three comparisons, and both save records.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("new_directory", type=Path)
    verify(cli.parse_args().new_directory.resolve())
