"""Replay the four published-game cameras against the selected release's response ledgers."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent


def compare(package, sdk, cameras, selected, output):
    read = lambda p: json.loads(p.read_bytes())
    expected = read(HERE / "release.json")["notebook"]
    assert read(selected / "results.json")["release_sha256"] == expected
    sys.path[:0] = [str(sdk), str(package / "installed")]
    suite = run_path(str(HERE.parents[1] / "submission-output/episode-boundaries/rehearse.py"))
    recordings = {game:(folder, turns) for game, folder, turns in suite["episodes"](cameras)}
    book = package / "sdcp-contest.ipynb"
    trial = sha256(book.read_bytes()).hexdigest()
    assert trial == read(HERE / "builds.json")["trial"]["notebook"]
    output.mkdir()
    result = {}
    with suite["server"](package / "installed", sdk, book, output / "listener") as (client, _):
        for game in ("off_line","blarglike","cavebots","asteroid_capitalist"):
            with gzip.open(selected / f"fresh-{game}.jsonl.gz", "rt") as source:
                reference = [(wire,action) for _,wire,_,action in map(json.loads,source)]
            with gzip.open(output / (game + ".jsonl.gz"), "wt") as log:
                _, result[game] = suite["play"](client, recordings[game], log, expected=reference)
    (output / "stock.json").write_text(json.dumps(dict(selected=expected,trial=trial,games=result),indent=2)+"\n")
    assert all(v["turns"] == v["matches_fresh"] == 149 for v in result.values())


if __name__ == "__main__":
    compare(*(Path(s).resolve() for s in sys.argv[1:]))
