"""Time both players on the identical Mac pictures and receipts before their first different arrow."""
import argparse
from contextlib import closing
from hashlib import file_digest
import json
from math import ceil
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import process_time_ns
from types import SimpleNamespace

from score import HERE, frames, ledger


def one(root, role):
    report = json.loads((HERE / "mac-diagnostic.json").read_bytes())
    end = report["first_different_action"]["frame"]
    if report["matching_picture_prefix"] < end // 4:
        raise ValueError("The two players had different pictures before the fork")
    package = root / "packages" / role
    with (package / "sdcp-contest.ipynb").open("rb") as notebook:
        if file_digest(notebook, "sha256").hexdigest() != report["players"][role]["notebook"]:
            raise ValueError("Different notebook")
    sys.path[:0] = [str(package / "installed"), str(package / "kit")]
    import agent
    game = json.loads((package / "kit/games.json").read_bytes())["games"]["blarglike"]
    info = {k: game[k] for k in ("controls", "description")}
    info.update(width=1600, height=1000, fps=20, grid_frames=4)
    folder = root / "games/parent"
    times = []
    player = agent.Agent()
    with closing(frames(folder / "decisions.zst", ledger(folder))) as pictures:
        for row, raw in pictures:
            if row["frame"] >= end:
                break
            info["remaining_s"] = 200 - row["seconds"]
            obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], image=raw, info=info,
                                  last_action=row["previous"], held={"keys": [], "buttons": []})
            start = process_time_ns()
            move = player.step(obs, [])
            times.append((process_time_ns() - start) / 1_000_000)
            if (move.tool, move.params) != (row["tool"], row["params"]):
                raise ValueError(f"Different decision at frame {row['frame']}")
    if len(times) != end // 4 - 1:
        raise ValueError("Incomplete shared prefix")
    return dict(turns=len(times), total_cpu_ms=sum(times), p95_cpu_ms=sorted(times)[ceil(.95 * len(times)) - 1])


def compare(root):
    rounds = []
    for order in (("parent", "trial"), ("trial", "parent")) * 2:
        runs = {}
        for role in order:
            raw = subprocess.check_output([sys.executable, __file__, root, "--role", role])
            runs[role] = json.loads(raw)
        rounds.append(dict(order=order, runs=runs))
    summary = {r: {k: statistics.median(run["runs"][r][k] for run in rounds)
                   for k in ("total_cpu_ms", "p95_cpu_ms", "turns")} for r in ("parent", "trial")}
    return dict(platform=platform.platform(), machine=platform.machine(), summary=summary, rounds=rounds)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path, help="Original or restored 200-second Mac pair")
    cli.add_argument("--role", choices=("parent", "trial"))
    args = cli.parse_args()
    result = one(args.root.resolve(), args.role) if args.role else compare(args.root.resolve())
    print(json.dumps(result, indent=2))
