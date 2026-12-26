"""Exercise the frozen candidate on independent organizer boards and the stock circuit."""

import argparse
import json
import platform
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
KEYBOARD = PILOT.parent
BENCH = KEYBOARD.parents[1]
PREVIOUS = KEYBOARD / "column-first"
CASES = {
    "known": (4, 4, 982643, "gap", 90),
    "fresh-a": (4, 4, 368159, "tile", 90),
    "fresh-b": (4, 4, 847321, "gap", 90),
}


def read(p):
    return json.loads(p.read_bytes())


def save(p, data):
    p.write_text(json.dumps(data, indent=2) + "\n")


def asset(cache, directory, name):
    cache.mkdir(parents=True, exist_ok=True)
    pins = read(directory / "archives.json")
    fetch = run_path(
        str(BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py")
    )["require_asset"]
    return fetch(cache, pins["release"], name, pins["files"])


def circuit(root, trial, kit, host):
    evidence = root / "evidence"
    package = read(PILOT / "package.json")
    script = BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py"
    subprocess.run(
        [
            sys.executable,
            script,
            root / "stock",
            "--kit",
            kit,
            "--candidate",
            trial,
            "--expected-notebook",
            package["notebook"],
            *(["--saves"] if host == "ubuntu" else []),
        ],
        check=True,
    )
    name = host + "-stock.tar.gz"
    archive = evidence / name
    run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](
        root / "stock/records", archive
    )
    previous = asset(root / "cache", PREVIOUS, name)
    compare = run_path(str(KEYBOARD / "prepared/stock_check.py"))["compare"]
    report = compare(
        host,
        previous,
        archive,
        trial / "sdcp-contest.ipynb",
        selected=PREVIOUS,
        study=PILOT,
        archives="archives.json",
    )
    save(evidence / (host + "-stock.json"), report)
    if not report["passed"]:
        raise ValueError("The archived public-game streams differ")


def play_case(root, case, selected, trial, kit, *, recount=False, upstream=None):
    import pilot

    pilot.run(
        SimpleNamespace(
            case=case,
            root=root,
            keyboard=KEYBOARD,
            selected=selected,
            trial=trial,
            kit=kit,
            upstream=upstream,
            recount=recount,
        ),
        cases=CASES,
        selected_first=("known", "fresh-b"),
    )


def native(root, case):
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("Run qualification on native x86-64 Linux")
    sys.path[:0] = [str(PILOT), str(KEYBOARD)]
    from native import stage_players, stage_upstream

    root.mkdir(parents=True, exist_ok=False)
    selected, trial, kit, evidence = stage_players(
        root, PILOT, "test_bounded_fifteen.py"
    )
    library = trial / "installed/fifteen_walk_v1.so"
    binary = library.read_bytes()
    if (
        binary[:6] != b"\x7fELF\x02\x01"
        or int.from_bytes(binary[18:20], "little") != 62
    ):
        raise ValueError("The compiled planner is not an x86-64 ELF shared object")
    runtime = {
        "host": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "library": library.name,
        "sha256": sha256(binary).hexdigest(),
    }
    save(evidence / "runtime.json", runtime)
    if case == "stock":
        circuit(root, trial, kit, "ubuntu")
        return
    play_case(root, case, selected, trial, kit, upstream=stage_upstream(root))
    replay = run_path(str(PILOT / "trace.py"))["replay"]
    result = replay(root / "games" / (case + "-trial/game"), trial, kit, KEYBOARD)
    resolved = str(library.resolve())
    mappings = [
        s
        for s in Path("/proc/self/maps").read_text().splitlines()
        if s.split()[-1] == resolved
    ]
    runtime["mapped_in_candidate_replay"] = any(
        "x" in line.split()[1] for line in mappings
    )
    save(evidence / "runtime.json", runtime)
    save(evidence / (case + "-trace.json"), result)
    if (
        result["matching_decisions"] != 449
        or not result["comparisons"]
        or not runtime["mapped_in_candidate_replay"]
    ):
        raise ValueError(
            "The native replay did not demonstrate the registered planner actions"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=(*CASES, "stock"))
    parser.add_argument("root", type=lambda s: Path(s).resolve())
    parser.add_argument("--mac-package", type=lambda s: Path(s).resolve())
    parser.add_argument("--kit", type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    if args.mac_package or args.kit:
        if not (
            platform.system() == "Darwin"
            and args.case == "stock"
            and args.mac_package
            and args.kit
        ):
            parser.error("Supply both paths for the Mac stock circuit")
        (args.root / "evidence").mkdir(parents=True, exist_ok=False)
        circuit(args.root, args.mac_package, args.kit, "mac")
    else:
        native(args.root, args.case)
