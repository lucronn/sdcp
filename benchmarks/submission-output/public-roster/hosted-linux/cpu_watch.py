"""Record container CPU from the host during the unchanged organizer schedule."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "racing-health/car-ink-bounds/stock-linux"))
from observe import game_in_log

COMMANDS = {
    ("/rehearse.py", "--cells"): "player",
    ("-m", "kaggle_evaluation.gga_gateway"): "organizer",
}
PERIOD = 3.0


def scopes(image):
    ids = subprocess.check_output(
        ["docker", "ps", "-q", "--filter", f"ancestor={image}"], text=True, timeout=4
    ).split()
    if not ids:
        return {}
    fields = "{{.Id}}\t{{.State.Pid}}\t{{.Path}}\t{{json .Args}}"
    lines = subprocess.check_output(
        ["docker", "inspect", "--format", fields, *ids], text=True, timeout=4
    ).splitlines()
    found = {}
    for line in lines:
        identity, pid, executable, arguments = line.split("\t")
        role = COMMANDS.get(tuple(json.loads(arguments)))
        if role is None or Path(executable).name not in ("python", "python3"):
            continue
        groups = Path("/proc", pid, "cgroup").read_text().splitlines()
        path, = [record[3:] for record in groups if record.startswith("0::")]
        group = Path("/sys/fs/cgroup") / Path(path).relative_to("/")
        if role in found or group == Path("/sys/fs/cgroup"):
            raise ValueError("Container does not have a distinct CPU scope")
        found[role] = (identity, group)
    if len({group for _, group in found.values()}) != len(found):
        raise ValueError("Player and organizer share a CPU scope")
    return found


def counters(known):
    result = {}
    for role, (identity, group) in known.items():
        values = dict(line.split() for line in (group / "cpu.stat").read_text().splitlines())
        result[role] = {"container": identity, "cgroup_inode": group.stat().st_ino,
                        "usec": int(values["usage_usec"])}
    return result


def play(root, image):
    log = root / "raw/gateway/process.log"
    known = {}
    with (root / "cpu-samples.jsonl").open("x", buffering=1) as output:
        def write(row):
            print(json.dumps(row, separators=(",", ":")), file=output)

        write({"schema": 1, "period_s": PERIOD, "counter": "cgroup v2 cpu.stat/usage_usec"})
        start = time.monotonic()
        with subprocess.Popen([sys.executable, "-u", HERE / "hosted_runner.py", root, image]) as run:
            while run.poll() is None:
                tick = time.monotonic()
                row = {"game": None}
                try:
                    row["game"] = game_in_log(log)
                    if row["game"] is not None:
                        if len(known) != len(COMMANDS):
                            known = scopes(image)
                        row["cpu"] = counters(known)
                except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                    row["error"] = type(error).__name__
                    known = {}
                row["t"] = round(time.monotonic() - start, 6)
                write(row)
                try:
                    run.wait(timeout=max(0, tick + PERIOD - time.monotonic()))
                except subprocess.TimeoutExpired:
                    pass
            write({"exit_code": run.returncode, "t": round(time.monotonic() - start, 6)})
            return run.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("image")
    args = parser.parse_args()
    raise SystemExit(play(args.root.resolve(), args.image))
