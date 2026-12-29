"""Test which part of each rewritten instruction changes the first reply."""
from contextlib import chdir
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def separate(text):
    start, tail = re.split(r"\. |, then ", text, maxsplit=1)
    return start, tail


def combine(before, after, switches):
    first, rest, goal = switches
    a, b = (before, after)[first], (before, after)[rest]
    if first == rest:
        controls = a["controls"]
    else:
        start = separate(a["controls"])[0]
        tail = separate(b["controls"])[1]
        controls = start + ". " + tail[0].upper() + tail[1:]
    return {"controls": controls, "description": (before, after)[goal]["description"]}


def run(bench, kit, book, prior):
    grader = bench / "combined-briefs/audit.py"
    assert digest(book)==prior["notebook"] and digest(grader)==prior["judge"]
    for directory, names in ((bench, "inputs"), (kit, "sdk")):
        for name, pin in prior[names].items():
            assert digest(directory / name)==pin
    replay = run_path(str(bench/"notebook-receipts/replay.py"))
    rules = [run_path(str(bench / name / "transfer.py"))
             for name in ("rewritten-controls", "rewritten-objectives")]
    stage = Path.cwd()
    modules = replay["restore"](book, bench / rules[0]["CELL_READER"], stage)
    assert modules == prior["modules"]
    sys.path[:0] = [str(stage), str(kit)]
    cells = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    helpers = run_path(str(bench/"disc-captures/proof.py"))["compile_helpers"](cells[-2])
    assert len(helpers) == 8
    camera = run_path(str(bench/"unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    records = {}
    for rule in rules:
        folder = Path(rule["__file__"]).parent
        with tarfile.open(folder / "openings.tar.xz") as archive:
            archive.extractall(stage/folder.name, filter="data")
        for name in rule["CASES"]:
            if name not in ("runner", "drag", "aim", "columns", "discs", "field"):
                continue
            packets, wire, moves = rule["recorded"](name, stage/folder.name/"openings"/name, camera)
            case = prior["cases"][name]
            assert (wire, moves) == (case["requests"], case["moves"])
            examples = case["results"]
            for label in ("fresh_1", "fresh_2"):
                row = examples[label]
                if row["matched"] or row["frame"] != 4 or row["actual"][0] != "skip":
                    continue
                key = name + "-" + label[-1]
                outcomes = {}
                for switches in product((0,1), repeat=3):
                    choice = "".join(map(str,switches))
                    brief = combine(examples["original"]["brief"], row["brief"], switches)
                    stream = [(dict(raw, info=dict(raw["info"],description=brief["description"])), tools, expected)
                              for raw, tools, expected in packets]
                    result,times = rules[0]["evaluate"](stream, brief["controls"])
                    if choice in ("000","111"):
                        source = examples["original" if choice=="000" else label]
                        assert brief==source["brief"]
                        assert json.loads(json.dumps(result))=={k:source[k] for k in result}
                    outcomes[choice] = dict(start=result.get("frame")!=4, reply_count=len(times),
                                            max_ms=max(times), brief=brief, **result)
                records[key]=outcomes
                print(key, [c for c,r in outcomes.items() if r["start"]],flush=True)
    assert len(records)==9
    loaded = replay["loaded_files"](stage,modules,kit)
    totals = {c:dict(first=sum(r[c]["start"] for r in records.values()),
                     full=sum(r[c]["matched"] for r in records.values())) for c in outcomes}
    print(totals,flush=True)
    return dict(notebook=digest(book),judge=digest(grader),loaded=sorted(loaded),totals=totals,
                fields=["launch","remaining controls","goal"],cases=records)


if __name__=="__main__":
    bench,kit,book,audit,out=(Path(p).resolve() for p in sys.argv[1:])
    with TemporaryDirectory() as folder,chdir(folder):
        report=run(bench,kit,book,read(audit))
    with out.open("x") as stream:
        print(json.dumps(report,indent=2),file=stream)
