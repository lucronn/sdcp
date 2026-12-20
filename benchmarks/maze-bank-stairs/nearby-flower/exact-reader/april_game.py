"""Run the filtered contestant once on its parent's completed April game."""
import argparse
import json
from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project","official","build","work","previous","study","packer"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    ids = json.loads((args.build / "identity.json").read_bytes())
    prior = json.loads((args.previous / "practice.json").read_bytes())
    assert prior["practice_date"] == "2026-04-24" and prior["notebook_sha256"] == ids["parent"]
    circuits = [json.loads((args.work / (m+".job.json")).read_bytes()) for m in ("ordinary","profiled")]
    assert all(j["notebook"] == ids["candidate"] and j["host"] == "mac" for j in circuits)
    assert circuits[0]["end_ns"] <= circuits[1]["start_ns"] < circuits[1]["end_ns"]
    run_path(str(args.study / "run.py"))["run_job"](
        args.project,args.official,args.work,"mac","april","candidate",
        {"candidate": args.build / "candidate.ipynb"}, day="2026-04-24", prior=args.previous,
        expected_notebook=ids["candidate"])
    run_path(str(args.study / "collect.py"))["collect"](args.work,args.work/"archives",args.packer,["april"])
