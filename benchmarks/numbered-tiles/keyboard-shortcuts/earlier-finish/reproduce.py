"""Check published cameras and replay both notebooks against their saved requests."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from assess import HOSTS
from games import HERE, KEYBOARD, PILOT, check_player, read, save


def untimed(trace):
    """The local processor clock will differ from the original replay."""
    for name in ("comparisons", "shorter_routes"):
        for row in trace[name]:
            row.pop("comparison_cpu_ms", None)
    return trace


def selected_trace(case, games, kit, selected):
    """Inspect the selected player's later route checks separately from the trial."""
    builds = HERE / "builds.json"
    check_player(selected / "installed", read(builds)["selected"], "selected")
    game = games / f"{case}-selected/game"
    replay = run_path(str(PILOT / "trace.py"))["replay"]
    trace = replay(game, selected, kit, KEYBOARD, builds=builds, role="selected")
    assert trace["matching_decisions"] == 449
    return untimed(trace)


def recount(host, case, work, kit, selected, trial, archive):
    work.mkdir(parents=True, exist_ok=False)
    with tarfile.open(archive) as saved:
        saved.extractall(work / "games", filter="data")
    subprocess.run([sys.executable, "-B", HERE / "games.py", case, work, kit,
                    selected, trial, "--recount"], check=True)
    expected = read(HERE / "scores.json")[host][case]
    assert read(work / case / "result.json") == expected
    trace = read(HERE / "traces.json")[host][case]
    assert untimed(read(work / case / "trace.json")) == untimed(trace)
    baseline = work / case / "selected_trace.json"
    save(baseline, selected_trace(case, work / "games", kit, selected))
    assert read(baseline) == read(HERE / "selected_traces.json")[host][case]
    return {role: (row["confirmed_swaps"], row["won_s"]) for role, row in expected["runs"].items()}


def reproduce(host, case, players, work):
    pins = read(HERE / "archives.json")
    cache = players / "downloads"
    cache.mkdir(exist_ok=True)
    tools = HERE.parents[2] / "maze-reserves/visible-charge/last-point/kaggle/records.py"
    name = f"{host}-{case}.tar.gz"
    camera = run_path(str(tools))["require_asset"](cache, pins["release"], name, pins["files"])
    return recount(host, case, work, players / "selected/kit", players / "selected",
                   players / "candidate", camera)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=HOSTS)
    parser.add_argument("case")
    parser.add_argument("players", type=Path, help="Directory made by prepare_players.py")
    parser.add_argument("work", type=Path, help="A new directory for this recount")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    if args.case not in HOSTS[args.host]:
        parser.error(f"Choose a recorded case from {HOSTS[args.host]}")
    print(reproduce(args.host, args.case, args.players.resolve(), args.work.resolve()))
