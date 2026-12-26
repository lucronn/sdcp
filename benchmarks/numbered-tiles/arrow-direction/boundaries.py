"""Replay both native arrow conventions on one uninterrupted notebook listener."""
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent

def run(live, package, sdk, output):
    output.mkdir()
    sys.path[:0] = [str(sdk),str(package/"installed")]
    suite = run_path(str(HERE.parents[1]/"submission-output/episode-boundaries/rehearse.py"))
    book = package/"sdcp-contest.ipynb"
    digest = sha256(book.read_bytes()).hexdigest()
    assert digest==json.loads((HERE/"builds.json").read_bytes())["trial"]["notebook"]
    counts = []
    with suite["server"](package/"installed",sdk,book,output/"listener") as (client,identity):
        for i, setting in enumerate(("tile","gap","tile")):
            folder = live/f"3-{setting}-trial/game"
            _, source, turns = next(suite["episodes"](folder))
            with gzip.open(output/f"{i}-{setting}.jsonl.gz","wt") as log:
                _, result = suite["play"](client,(source,turns),log)
            os.kill(identity["pid"],0)
            counts.append(dict(preference=setting,turns=result["turns"],matching_live=result["matches_live"]))
    (output/"boundaries.json").write_text(json.dumps(dict(notebook=digest,listener_pid=identity["pid"],
                                                         episodes=counts),indent=2)+"\n")
    assert all(row["turns"]==row["matching_live"]==149 for row in counts)

if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
