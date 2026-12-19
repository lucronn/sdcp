"""Play the frozen contestant through the organizer using the registered host order."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(host, project, kit, notebook, output):
    spec = json.loads(Path(__file__).with_name("protocol.json").read_bytes())
    assert digest(notebook) == spec["candidate"]
    for name in ("practice_notebook", "practice_timing"):
        assert digest(project / (name + ".py")) == spec[name]
    env = dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1")
    output.mkdir()
    exits = []
    for slot in spec["order"][host]:
        dated = slot in spec["dated"]
        layout = spec["circuits"]
        day = slot if dated else layout["date"]
        options = ["--game", "blarglike", "--minutes", "10", "--maze-motion"] if dated else [
            "--games", "all", "--minutes", str(layout["minutes"])]
        if slot == "profiled":
            options.append(layout["profile_option"])
        command = [sys.executable, str(project / "practice_notebook.py"), str(notebook), str(output / slot),
                   "--official", str(kit), "--practice-date", day, *layout["options"], *options]
        record = dict(host=host, slot=slot, role="trial", date=day, notebook=spec["candidate"],
                      options=command[6:], start_ns=time.monotonic_ns())
        print(host, slot, "started", flush=True)
        with (output / (slot + ".log")).open("x") as log:
            status = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=False)
        record.update(end_ns=time.monotonic_ns(), exit=status.returncode)
        (output / (slot + ".job.json")).write_text(json.dumps(record, indent=2) + "\n")
        exits.append(status.returncode)
        print(host, slot, status.returncode, flush=True)
    return any(exits)


if __name__ == "__main__":
    sys.exit(run(sys.argv[1], *(Path(s).resolve() for s in sys.argv[2:])))
