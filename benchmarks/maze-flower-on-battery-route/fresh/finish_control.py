"""Finish the second registered slot after the usual runner reports a wall-capped first game."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import time

project, kit, book, root, spec_path = (Path(s).resolve() for s in sys.argv[1:])
spec = json.loads(spec_path.read_bytes())
(entry,) = spec["dates"]
assert entry["order"] == ["trial", "selected"]
day = entry["date"]
first = root / (day + "-trial.job.json")
while not first.exists():
    time.sleep(10)
job = json.loads(first.read_bytes())
if job["exit"] != 0:
    raw = json.loads((root / (day + "-trial") / "practice.json").read_bytes())
    assert raw["wall_capped_s"] == raw["game_s"] and 0 < raw["game_s"] < 600
    assert sha256(book.read_bytes()).hexdigest() == spec["selected"]
    name = day + "-selected"
    assert not (root / name).exists()
    args = [sys.executable, str(project / "practice_notebook.py"), str(book), str(root / name),
            "--official", str(kit), "--game", spec["game"], "--minutes", str(spec["minutes"]),
            "--practice-date", day, *spec["practice_options"]]
    start = time.monotonic_ns()
    with (root / (name + ".log")).open("x") as log:
        child = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, check=False)
    second = dict(role="selected", date=day, notebook=spec["selected"], start_ns=start,
                  end_ns=time.monotonic_ns(), exit=child.returncode)
    (root / (name + ".job.json")).write_text(json.dumps(second, indent=2) + "\n")
    print(name, child.returncode)
