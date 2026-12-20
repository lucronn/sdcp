"""Run and archive the frozen notebook's two four-game starter circuits."""
import argparse
import json
from pathlib import Path
from runpy import run_path


def run(host, project, official, build, work, study, packer):
    identity = json.loads((build / "identity.json").read_bytes())
    book = build / "candidate.ipynb"
    play = run_path(str(study / "run.py"))["run_job"]
    collect = run_path(str(study / "collect.py"))["collect"]
    work.mkdir(parents=True, exist_ok=True)
    modes = ("ordinary", "profiled") if host == "mac" else ("profiled", "ordinary")
    for mode in modes:
        play(project, official, work, host, mode, "candidate", {"candidate": book},
             profiled=mode=="profiled", expected_notebook=identity["candidate"])
        collect(work, work / "archives", packer, [mode])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("mac", "linux"))
    for name in ("project", "official", "build", "work", "study", "packer"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
