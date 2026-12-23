"""Time only matched May decisions before the first alternate look."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "moving-lanes/transfer/multiple-frogs"))
from replay import replay


def read(path):
    return json.loads(path.read_bytes())


def sample(source, kit, game, handoff):
    times = []
    moves = replay(source, kit, game, decision_times=times)
    assert moves["matching"] == moves["turns"] == len(times)
    pictures = read(game / "pictures.json")
    def group(indices):
        data = [times[i] / 1_000_000 for i in indices]
        return {"decisions":len(data), "total_ms":sum(data), "p95_ms":sorted(data)[ceil(.95*len(data))-1]}
    start = next(i for i,p in enumerate(pictures) if p["seconds"] == handoff)
    return {"map":group(range(start)), "steering":group(range(start, len(times))),
            "first_seconds":pictures[0]["seconds"], "last_seconds":pictures[-1]["seconds"]}


def measure(parent, candidate, kit, original):
    data = read(HERE / "repeated-corridor/earlier-cameras.json")
    change = data["games"]["k"]["trial_on_recording"]["first_difference"]
    native = read(HERE / "exhausted-map/native-may.json")
    handoff = native["actual_transition"]["handoff"]["seconds"]
    assert read(original / "practice.json")["notebook_sha256"] == data["pins"]["compared_parent"]["notebook"]
    pins = {}
    for name, src, expected in (("parent", parent, "compared_parent"), ("candidate", candidate, "trial")):
        with TemporaryDirectory() as tmp:
            book = Path(tmp) / "player.ipynb"
            subprocess.run([sys.executable,"build_submission.py",book],cwd=src,check=True,capture_output=True)
            pins[name] = sha256(book.read_bytes()).hexdigest()
            assert pins[name] == data["pins"][expected]["notebook"]
    with TemporaryDirectory() as tmp:
        game = Path(tmp) / original.name
        game.mkdir()
        pictures = read(original / "pictures.json")
        stop = next(i for i,p in enumerate(pictures) if p["frame"] == change["frame"])
        assert pictures[stop]["image"] == change["jpeg"]
        (game / "pictures.json").write_text(json.dumps(pictures[:stop]))
        (game / "turns.jsonl").write_bytes(b"".join((original/"turns.jsonl").read_bytes().splitlines(True)[:stop]))
        for item in ("pictures","practice.json"):
            (game/item).symlink_to((original/item).resolve())
        sources = {"parent":parent,"candidate":candidate}
        runs = {role:[] for role in sources}
        for pair in range(5):
            for role in (("parent","candidate") if pair%2 == 0 else ("candidate","parent")):
                args = [sys.executable,__file__,"--sample",sources[role],kit,game,str(handoff)]
                runs[role].append(json.loads(subprocess.check_output(args)))
    medians = {}
    for group in ("map","steering"):
        n = {r[group]["decisions"] for rows in runs.values() for r in rows}
        assert len(n) == 1
        medians[group] = {"decisions":n.pop(), **{
            role: {key:median(r[group][key] for r in rows) for key in ("total_ms","p95_ms")}
            for role,rows in runs.items()}}
    return {"notebooks":pins, "original_archive":data["games"]["k"]["archive_sha256"], "handoff_seconds":handoff,
            "first_changed_decision_excluded":change["seconds"], "platform":platform.platform(),
            "python":platform.python_version(), "clock":"thread_time_ns around Agent.step",
            "medians":medians, "samples":runs}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--sample",action="store_true")
    cli.add_argument("args",nargs=4)
    opts=cli.parse_args()
    if opts.sample:
        result=sample(*map(Path,opts.args[:3]),float(opts.args[3]))
    else:
        result=measure(*[Path(v).resolve() for v in opts.args])
    print(json.dumps(result,indent=2))
