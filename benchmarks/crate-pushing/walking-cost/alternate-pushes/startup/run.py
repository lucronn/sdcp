"""Run the preregistered startup comparisons on the public game clock."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY.parent))
from play import BENCH, CRATES, FILES, play
from measure import inspect, lines, read_json

TARGETS = ("79", "100")
ROLES = ("previous", "candidate")
PAIRS = [f"{case}-{n}" for case in TARGETS for n in (1, 2, 3)] + ["153-1", "mirrored-1"]


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def releases():
    previous = dict(read_json(STUDY.parent / "builds.json"), release="warehouse-footsteps")
    return {"previous": previous, "candidate": read_json(STUDY / "release.json")}


def startup_cost(packages, kit, roles):
    samples = {role: [] for role in roles}
    for repeat in range(3):
        for role in (roles if repeat % 2 == 0 else reversed(roles)):
            package = packages[role]
            cells = read_json(package / "sdcp-contest.ipynb")["cells"]
            with TemporaryDirectory() as folder:
                source = Path(folder)
                for cell in cells:
                    rows = cell["source"]
                    if rows and rows[0].startswith("%%writefile ") and rows[0].strip().endswith(".py"):
                        name = rows[0].split()[1]
                        (source / name).write_text("".join(rows[1:]))
                helpers = sorted((package / "installed").glob("*.so"))
                assert len(helpers) == 6
                for helper in helpers:
                    shutil.copyfile(helper, source / helper.name)
                row = subprocess.check_output([sys.executable, STUDY / "start_cost.py", source, kit], text=True)
                samples[role].append(json.loads(row))
    return samples


def measure_pair(root, pair):
    case, _ = pair.split("-")
    pins = releases()
    results = {}
    for role in ROLES:
        folder = root / f"{case}-{role}"
        game = inspect(folder, case, pins[role]["notebook"])
        timings = lines(folder / "decision-timings.jsonl")
        turns = lines(folder / "turns.jsonl")
        assert [r["frame"] for r in timings] == [r["frame"] for r in turns]
        assert all(r["ok"] and r["relay_ms"] == t["relay_ms"] for r,t in zip(timings,turns))
        first = timings[0]
        game["first"] = {"frame": first["frame"], "cpu_ms": first["agent_thread_cpu_ns"] / 1e6,
                         "agent_wall_ms": first["agent_wall_ns"] / 1e6, "reply_ms": first["relay_ms"]}
        game["ordered_keys"] = [r["key"] for r in turns if r["tool"] == "press_key"]
        results[role] = game
    previous, candidate = (results[r] for r in ROLES)
    assert all(previous[k] == candidate[k] for k in ("opening", "seed", "viewport", "brief"))
    return {"pair": pair, "runs": results, "matching_keys": previous["ordered_keys"] == candidate["ordered_keys"]}


def retain(root, archive, case):
    with tarfile.open(archive, "w:gz", compresslevel=3) as packed:
        for role in ROLES:
            folder = root / f"{case}-{role}"
            for name in (*FILES, "decision-timings.jsonl"):
                path = folder / name
                if path.exists():
                    packed.add(path, arcname=f"{folder.name}/{name}")
        for path in [*root.glob("*.log"), root / "startup-clocks.json", root / "result.json"]:
            if path.is_file():
                packed.add(path, arcname=path.name)


def run(root, mode, host, kit, packages, evidence, stock_reference=None):
    if mode == "stock":
        standard = run_path(str(BENCH / "four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"))["standard"]
        standard(host, root / "stock", kit, packages["candidate"], evidence, stock_reference,
                 study=STUDY, reference=CRATES / "pictured-movement")
        return
    case, repeat = mode.split("-")
    candidate_first = (case in ("79", "153")) == (int(repeat) % 2 == 1)
    order = tuple(reversed(ROLES)) if candidate_first else ROLES
    root.mkdir(parents=True, exist_ok=False)
    try:
        play(root, kit, packages["previous"], packages["candidate"], case,
             order=order, pins={r: p["notebook"] for r,p in releases().items()})
        write(root / "startup-clocks.json", startup_cost(packages, kit, order))
        result = measure_pair(root, mode)
        result["order"] = list(order)
        write(root / "result.json", result)
    finally:
        retain(root, evidence / (mode + ".tar.gz"), case)


def hosted_packages(root, stock):
    stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    install = run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"]
    packages = {}
    for role, pins in releases().items():
        if stock and role == "previous":
            continue
        package = root / role
        stage(package, notebook_release=pins)
        install(package)
        (package / "installed").symlink_to("source", target_is_directory=True)
        if role == "candidate":
            shutil.copyfile(STUDY / "package.json", package / "package.json")
        packages[role] = package
    return packages["candidate"] / "kit", packages


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("modes", nargs="+", choices=[*PAIRS, "stock"])
    parser.add_argument("--local", nargs=3, type=Path, metavar=("SDK", "PREVIOUS", "CANDIDATE"))
    parser.add_argument("--stock-reference", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    if args.local:
        kit, previous, candidate = (p.resolve() for p in args.local)
        packages = {"previous": previous, "candidate": candidate}
    else:
        kit, packages = hosted_packages(root, args.modes == ["stock"])
    for mode in args.modes:
        run(root / mode, mode, "mac" if args.local else "ubuntu", kit, packages, evidence, args.stock_reference)
