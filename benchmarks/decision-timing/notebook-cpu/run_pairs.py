"""Run the registered flights and sample the kernel CPU masks of their live processes."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def descendants(root):
    listing = subprocess.check_output(["ps", "-e", "-o", "pid=,ppid="], text=True)
    children = defaultdict(list)
    for row in listing.splitlines():
        pid, parent = map(int, row.split())
        children[parent].append(pid)
    todo = [root]
    found = []
    while todo:
        pid = todo.pop()
        todo.extend(children[pid])
        found.append(pid)
    return found


def kernel_masks(roots):
    masks = Counter()
    for pid in roots:
        for task in Path(f"/proc/{pid}/task").glob("*/status"):
            try:
                lines = task.read_text().splitlines()
            except (FileNotFoundError, ProcessLookupError):
                continue
            mask = next(
                v.split()[1] for v in lines if v.startswith("Cpus_allowed_list:")
            )
            masks[mask] += 1
    return dict(sorted(masks.items()))


def snapshot(pid, output):
    ready = json.loads((output / "notebook/listening.json").read_bytes())
    processes = descendants(pid)
    participant = ready["pid"]
    if participant not in processes:
        return None
    renderers = []
    for child in processes:
        try:
            proc = Path(f"/proc/{child}")
            binary = proc.joinpath("exe").readlink().name
            argv = proc.joinpath("cmdline").read_bytes().replace(b"\0", b" ").split()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if ("chrome" in binary or "headless" in binary) and b"--type=renderer" in argv:
            renderers.append(child)
    kinds = {"gateway": [pid], "notebook": [participant], "renderer": renderers}
    return dict(
        notebook=ready["notebook_sha256"],
        renderer_processes=len(renderers),
        thread_masks={k: kernel_masks(pids) for k, pids in kinds.items()},
    )


def play(project, staged, notebook, work, name, day, mode, protocol):
    output = work / name
    cmd = [
        sys.executable,
        str(staged / "practice_notebook.py"),
        str(notebook),
        str(output),
        "--official",
        str(project / "official"),
        "--game",
        protocol["game"],
        "--minutes",
        str(protocol["seconds"] / 60),
        "--practice-date",
        day,
        "--hash-frames",
        "--reuse-tool-catalog",
        "--profile-decisions",
    ]
    if mode == "split":
        cmd.append("--separate-notebook-cpu")
    assert not output.exists()
    sample = None
    with output.with_suffix(".log").open("x") as log:
        proc = subprocess.Popen(
            cmd,
            cwd=project,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=dict(os.environ, GGA_PER_GAME_CAP_S="340"),
        )
        try:
            while proc.poll() is None:
                if sample is None:
                    turns = output / "turns.jsonl"
                    if turns.is_file() and turns.stat().st_size > 12_000:
                        before = time.monotonic_ns()
                        seen = snapshot(proc.pid, output)
                        if seen and all(seen["thread_masks"].values()):
                            sample = dict(
                                **seen,
                                mode=mode,
                                caller_cpus=sorted(os.sched_getaffinity(0)),
                                elapsed_ns=time.monotonic_ns() - before,
                            )
                            (output / "live-cpus.json").write_text(
                                json.dumps(sample, indent=2) + "\n"
                            )
                if sample is not None:
                    proc.wait()
                else:
                    time.sleep(0.5)
            if proc.returncode:
                raise RuntimeError(f"{name} exited {proc.returncode}, see {log.name}")
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
    if sample is None:
        print(f"{name} completed without verified live CPU masks", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("project", "staged", "notebook", "work"):
        p.add_argument(key, type=lambda s: Path(s).resolve())
    p.add_argument(
        "--start-at",
        help="Resume at a registered run, keeping all preceding completed games.",
    )
    p.add_argument(
        "--supplement",
        action="store_true",
        help="Play the additional registered July 23 pair.",
    )
    args = p.parse_args()
    rules = json.loads((HERE / "protocol.json").read_bytes())
    if args.supplement:
        rules["runs"] = json.loads((HERE / "supplement.json").read_bytes())["runs"]
    assert sha256(args.notebook.read_bytes()).hexdigest() == rules["notebook"]
    names = [r[0] for r in rules["runs"]]
    start = names.index(args.start_at) if args.start_at else 0
    for name in names[:start]:
        if not (args.work / name / "practice.json").is_file():
            raise RuntimeError(f"Cannot resume past incomplete game {name}")
    for name, day, mode in rules["runs"][start:]:
        play(
            args.project, args.staged, args.notebook, args.work, name, day, mode, rules
        )
        print(name, "complete", flush=True)


if __name__ == "__main__":
    main()
