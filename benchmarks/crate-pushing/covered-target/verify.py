"""Rebuild the published measurements from downloaded notebooks, pictures and game records."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory
from measure import HERE, measure, read


def unpack(archive, root):
    with tarfile.open(archive) as handle:
        handle.extractall(root,filter="data")
    return root


def verify(assets, model):
    for name, meta in read(HERE/"archives.json").items():
        path = assets/name
        assert path.stat().st_size == meta["bytes"] and sha256(path.read_bytes()).hexdigest() == meta["sha256"], name
    pins = read(HERE/"builds.json")
    assert sha256((assets/"experimental.ipynb").read_bytes()).hexdigest() == pins["trial"]["notebook"]
    qualification = run_path(str(HERE/"selection/outcome.py"))["report"]
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        stock = unpack(assets/"stock-comparisons.tar.gz",root/"stock")
        for host in ("mac","ubuntu"):
            records = unpack(assets/f"{host}-discovery.tar.gz",root/host)
            measured = measure(records,model)
            assert measured == read(HERE/(host+".json")), host
            puzzles = unpack(assets/f"{host}-selection-puzzles.tar.gz",root/(host+"-selection"))
            actual = qualification(puzzles,stock/host,stock/host/"previous",assets/"sdcp-contest.ipynb",
                                   HERE/"selection/package.json",model)
            assert actual == read(HERE/"selection"/(host+".json")), host
            print(host,"covered starts and ordinary games verified. Selection criteria:",actual["passed"])
    summary = read(HERE/"roster.json")
    counts = Counter()
    with gzip.open(assets/"eight-game-controls.jsonl.gz","rt") as stream:
        for line in stream:
            row = json.loads(line)
            assert row["matches"] and row["recorded"] == row["replay"] and row["frame"] == (counts[row["game"]]+1)*4
            counts[row["game"]] += 1
    assert counts == {k:v["matching"] for k,v in summary["episodes"].items()}
    assert sum(counts.values()) == summary["matching_controls"] == summary["verified_requests"]
    print(sum(counts.values()),"original mixed-roster controls matched")
    returned = read(HERE/"selection/kaggle.json")
    saved = returned["save"]
    assert saved["status"] == "COMPLETE" and saved["is_private"]
    assert not any(saved[k] for k in ("enable_internet","enable_gpu","enable_tpu"))
    assert saved["release_notebook"] == sha256((assets/"sdcp-contest.ipynb").read_bytes()).hexdigest()
    assert saved["source_cells"] == len(read(assets/"sdcp-contest.ipynb")["cells"])
    assert saved["compiled_helpers_in_output"] == read(HERE/"selection/package.json")["native_helpers"]
    returned_counts = Counter()
    with gzip.open(assets/"kaggle-returned-controls.jsonl.gz","rt") as stream:
        for line in stream:
            row = json.loads(line)
            assert row["matches"] and row["recorded"] == row["replay"]
            assert row["frame"] == (returned_counts[row["layout"]]+1)*4
            returned_counts[row["layout"]] += 1
    assert returned_counts == {k:v["matching_controls"] for k,v in returned["local_replays"].items()}
    print(sum(returned_counts.values()),"controls matched from the notebook Kaggle returned")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path)
    p.add_argument("tessdata",type=Path)
    a=p.parse_args()
    verify(a.assets,a.tessdata.resolve())
