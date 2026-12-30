"""Verify both prior maze recordings and lock the release, tests and selection criteria."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def release(root, players):
    checks = root / "checks"
    receipt = read(checks / "qualification.json")
    assert receipt["parent"] == players["parent"]
    assert receipt["notebook"] == receipt["normal_rebuild"] == players["trial"]
    assert receipt["patch"] == digest(HERE / "opening-timing.patch")
    assert receipt["patch_builds"] == 2 and receipt["changed"] == ["agent.py"]
    assert receipt["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert sum(receipt["retained_road_tests"].values()) == 77
    assert receipt["language"]["candidate"]["matrix"] == 144
    assert digest(checks / "commands.jsonl") == receipt["commands"]
    logs = list(map(json.loads, (checks / "commands.jsonl").read_bytes().splitlines()))
    assert len(logs) == 27 and all(row["exit"] == 0 for row in logs)
    for name, pin in receipt["reports"].items():
        assert digest(checks / name) == pin
    assert read(root / "build.json")["files"]["agent.py"] == receipt["agent"]


def controls(root, players):
    tests = {}
    for role in ("prior", "trial"):
        reserve = read(root / f"{role}-reserve.json")
        wait = read(root / f"{role}-wait.json")
        assert reserve["notebook"] == wait["notebook"] == players[role]
        retained = dict(reserve["navigation"], **reserve["reserve"])
        assert len(retained) == reserve["cases"] == 69
        assert len(wait["results"]) == wait["cases"] == 56
        tests[role] = dict(retained=retained, wait=wait["results"])
    assert tests["prior"]["retained"] == tests["trial"]["retained"]
    a, b = (tests[role]["wait"] for role in ("prior", "trial"))
    assert a.keys() == b.keys()
    changes = {k: [v, b[k]] for k, v in a.items() if v != b[k]}
    assert changes == {"route_wall": ["ArrowRight", "ArrowDown"],
                       "route_upward_wait": ["ArrowUp", "ArrowDown"],
                       "retry_wall": ["ArrowRight", "ArrowDown"]}
    return changes


def freeze(bench, root):
    players = dict(parent=read(bench / "maze-return-stairs/parent.json")["notebook"],
                   prior=read(bench / "maze-retry-charge/trial.json")["notebook"],
                   trial=read(root / "build.json")["notebook"])
    assert len(set(players.values())) == 3
    release(root, players)
    changes = controls(root, players)
    for name, role, source, frame, old, new in (
        ("parent", "parent", "maze-return-stairs/parent.json", 9652, "ArrowLeft", "ArrowUp"),
        ("previous", "prior", "maze-retry-charge/trial.json", 9756, "ArrowRight", "ArrowDown"),
    ):
        fork = read(root / f"fork-{name}.json")
        assert digest(bench / source) == digest(root / (name + ".json")) == fork["report"]
        assert fork["source"] == players[role] and fork["notebook"] == players["trial"]
        first = fork["first"]
        assert first["frame"] == frame == (first["same"] + 1) * 4
        assert first["original"] == ["press_key", {"key": old}]
        assert first["candidate"] == ["press_key", {"key": new}]
    prior = read(bench / "maze-retry-charge/freeze.json")
    helpers = dict(prior["helpers"])
    for name, value in helpers.items():
        assert digest(bench / name) == value
    for name in ("compare.py", "record.py", "test_reserve.py", "picture.py"):
        path = "maze-retry-charge/" + name
        helpers[path] = digest(bench / path)
    for path in ("unfamiliar-game-coverage/verify_stock.py", "round-entry/single-opening/opening.py"):
        helpers[path] = digest(bench / path)
    scripts = ("opening-timing.patch", "test_wait.py", "fork.py", "register.py")
    reports = ("build.json", "imports.json", "checks/qualification.json",
               "prior-wait.json", "trial-wait.json", "prior-reserve.json", "trial-reserve.json",
               "parent.json", "previous.json", "fork-parent.json", "fork-previous.json")
    board = dict(prior["board"], first_changed_frame=9756, old="ArrowRight", new="ArrowDown",
                 minimum_charge=3, prior_charge=2)
    del board["minimum_charge_gain"]
    transfer = dict(prior["transfer"], salt="maze-wall-waits-{comment}")
    return dict(notebooks=players, helpers=helpers, scripts={k: digest(HERE / k) for k in scripts},
                reports={k: digest(root / k) for k in reports}, controlled_changes=changes,
                board=board, transfer=transfer, errors_allowed=0, missing_allowed=0, technical_retries=1)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("bench", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(freeze(args.bench, args.root), indent=2, allow_nan=False))
