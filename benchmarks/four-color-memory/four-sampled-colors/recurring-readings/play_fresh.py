"""Play both frozen notebooks on a new one-minute Easy board and verify the original pictures."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
REFERENCE = HERE.parents[1] / "visible-click-response/contest-selection/first-fade"
sys.path.insert(0, str(REFERENCE))
from fresh_trial import cache, labels, read, registered_case, stage


def play(root, kit, previous, trial, evidence):
    root.mkdir(parents=True)
    evidence.mkdir(parents=True, exist_ok=True)
    cache(root / "offline")
    board = root / "board"
    stage("easy", kit, board, root / "offline", viewport=[1512, 982])
    pins = {"previous":read(REFERENCE / "release.json"), "trial":read(HERE / "candidate.json")}
    headings = labels() | read(REFERENCE.parents[1] / "headings.json") | read(HERE.parent / "headings.json") | read(REFERENCE / "full-headings.json")
    cases = {}
    controls = {}
    for role, package in (("previous", previous), ("trial", trial)):
        camera = root / role
        book = package / "sdcp-contest.ipynb"
        source = package / ("installed" if (package / "installed").exists() else "source")
        if sha256(book.read_bytes()).hexdigest() != pins[role]["notebook"]:
            raise ValueError("Unexpected player")
        with (evidence / (role + ".log")).open("wb") as log:
            proc = subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py", source, board, book, camera, "memory",
                                   "--minutes","1", "--day","2029-04-02", "--seed-salt","recurring-pad-readings"],
                                  stdout=log, stderr=subprocess.STDOUT)
        if camera.is_dir():
            run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](camera, evidence / (role+"-easy.tar.gz"))
        proc.check_returncode()
        cases[role] = registered_case(camera, "easy", role, headings, pins, seconds=60)
        turns = [json.loads(line) for line in (camera / "turns.jsonl").read_bytes().splitlines()]
        controls[role] = {r["frame"]: (r["tool"], r["params"]) for r in turns}
        print(role, cases[role]["completed"], flush=True)
    a,b = cases.values()
    assert (a["opening"],a["seed"]) == (b["opening"],b["seed"])
    ticks = controls["previous"].keys() & controls["trial"].keys()
    out = {"games":cases, "shared_turns":len(ticks),
           "matching_controls":sum(controls["previous"][t] == controls["trial"][t] for t in ticks)}
    out["passed"] = (a["completed"] is not None and a["completed"] == b["completed"] and a["completed"] >= 6
                     and all(row["decisions"] == 299 and row["frames"] == 1196 for row in cases.values()))
    (evidence / "fresh.json").write_text(json.dumps(out, indent=2) + "\n")
    if not out["passed"]:
        raise ValueError("Fresh round or camera criterion missed")


if __name__ == "__main__":
    play(*(Path(arg).resolve() for arg in sys.argv[1:]))
