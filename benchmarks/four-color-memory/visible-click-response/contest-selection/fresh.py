"""Run the three pinned contestants in both modes and score the pictures independently."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
MEMORY = HERE.parents[1] / "flash-format/independent-modes"
sys.path.insert(0, str(MEMORY / "printed-buttons"))
from run_games import game
sys.path.insert(0, str(MEMORY / "printed-buttons/first-turn/pad-surfaces"))
from compare import labels, registered_case

ROLES = {"easy": ["selected", "trial", "memory"], "hard": ["memory", "trial", "selected"]}


def read(path):
    return json.loads(path.read_bytes())


def cache(root, offline=None):
    pins = read(MEMORY / "offline.json")
    if offline is not None:
        raw = offline.read_bytes()
    else:
        with urlopen(f"https://github.com/lucronn/sdcp/releases/download/{pins['release']}/{pins['asset']}",
                     timeout=60) as response:
            raw = response.read()
    if sha256(raw).hexdigest() != pins["sha256"]:
        raise ValueError("The memory game or its offline dependencies differ from their pinned release")
    from io import BytesIO
    with tarfile.open(fileobj=BytesIO(raw)) as archive:
        archive.extractall(root, filter="data")


def score(root, pins):
    titles = (labels() | read(HERE.parent / "headings.json")
              | read(HERE.parents[1] / "four-sampled-colors/headings.json"))
    games = {}
    for mode, roles in ROLES.items():
        group = {}
        for role in roles:
            folder = root / f"{mode}-{role}"
            data = registered_case(folder, mode, role, titles, pins)
            turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
            info = read(folder / "practice.json")
            group[role] = {"seed": data["seed"], "opening": data["opening"], "rounds": data["completed"],
                           "decisions": data["decisions"], "photos": data["frames"],
                           "clicks": sum(t["tool"] == "click" for t in turns),
                           "errors": info["agent_errors"], "refused": info["refused"], "dropped": info["dropped"],
                           "camera": data}
        games[mode] = group
    readings = [r for group in games.values() for r in group.values()]
    same = len({(r["opening"], r["seed"]) for r in readings}) == 1
    complete = all(r["decisions"] == 149 and r["photos"] == 596 and r["rounds"] is not None
                   and not (r["errors"] or r["refused"] or r["dropped"]) for r in readings)
    meets = complete and same and all(g["trial"]["rounds"] >= max(3, g["memory"]["rounds"])
                                       and g["trial"]["rounds"] > g["selected"]["rounds"] for g in games.values())
    return {"games": games, "matched_opening_and_seed": same, "complete": complete, "passed": meets}


def run(root, kit, packages, offline):
    root.mkdir(parents=True, exist_ok=False)
    cache(root / "offline", offline)
    pins = read(HERE / "parents.json") | {"trial": read(HERE / "candidate.json")}
    for role, pack in packages.items():
        if sha256((pack / "sdcp-contest.ipynb").read_bytes()).hexdigest() != pins[role]["notebook"]:
            raise ValueError(f"Wrong {role} contestant")
    for mode, roles in ROLES.items():
        config = [mode, [1512, 982], "2029-02-18", "contest-memory-handoff", roles]
        game(mode, root, kit, root / "offline", packages, settings=config, minutes=.5)
        print(mode, "recorded", flush=True)
    result = score(root, pins)
    (root / "fresh.json").write_text(json.dumps(result, indent=2) + "\n")
    print({name: {k: r["rounds"] for k, r in g.items()} for name, g in result["games"].items()}, flush=True)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("root", "kit", "selected", "memory", "trial"):
        cli.add_argument(name, type=lambda x: Path(x).resolve())
    cli.add_argument("--offline", type=Path)
    a = cli.parse_args()
    if not run(a.root, a.kit, {"selected": a.selected, "memory": a.memory, "trial": a.trial}, a.offline)["passed"]:
        raise SystemExit("Fresh-game criteria failed; the full camera results have been retained.")
