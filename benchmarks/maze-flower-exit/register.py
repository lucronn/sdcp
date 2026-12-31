"""Verify the installed release, direct controls and native camera replays before play."""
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


def controls(prior, root, players):
    for name, count, keys in (("reserve", 69, ("navigation", "reserve")), ("wait", 56, ("results",))):
        old, new = (read(path / f"trial-{name}.json") for path in (prior, root))
        assert old["notebook"] == players["prior"] and new["notebook"] == players["trial"]
        assert old["cases"] == new["cases"] == count
        assert all(old[key] == new[key] for key in keys)
    old, new = (read(root / f"{role}-exit.json") for role in ("prior", "trial"))
    assert old["notebook"] == players["prior"] and new["notebook"] == players["trial"]
    assert old["cases"] == len(old["results"]) == len(new["results"]) == 37
    assert len(new["direct"]) == 24 and new["cases"] == 61
    changes = {k: [v, new["results"][k]] for k, v in old["results"].items() if v != new["results"][k]}
    assert changes == {"first_fork": ["ArrowLeft", "ArrowRight"], "pending": ["ArrowLeft", "skip"],
                       "confirmed_landing": ["skip", "ArrowRight"], "third_approach": ["ArrowLeft", "ArrowRight"],
                       "exact_deficit": ["ArrowLeft", "ArrowRight"]}
    return changes


def replays(prior, root, players, reports):
    decoder = "b9c3fe4042440c60b206e1ce095e720a28750702288ffa88fce69812fd579cb2"
    retained = 0
    for name in ("trial", "pair0-trial", "pair1-trial", "pair2-trial", "pair3-trial"):
        file = f"probe-{name}.json"
        reports.append(file)
        probe = read(root / file)
        report = prior / (name + ".json")
        assert probe["source"] == read(report)["notebook"] == players["prior"]
        assert probe["notebook"] == players["trial"] and probe["decoder"] == decoder
        assert probe["report"] == digest(report)
        assert probe["pictures"] == read(report)["replayed"] == (2999 if name == "trial" else 1199)
        if name != "pair3-trial":
            assert probe["first"] is None and probe["same"] == probe["pictures"]
            retained += probe["same"]
        else:
            assert digest(root / "previous.json") == probe["report"]
            first = probe["first"]
            assert probe["same"] == first["same"] == 204 and first["frame"] == 820
            assert first["original"] == ["press_key", {"key": "ArrowLeft"}]
            assert first["candidate"] == ["press_key", {"key": "ArrowRight"}]
    assert retained == 6596
    for index, frame in ((1, 4396), (2, 1300)):
        files = [f"{kind}-{index}.json" for kind in ("plain-prior", "plain-trial", "native-prior")]
        reports.extend(files)
        old, new, native = (read(root / name) for name in files)
        assert old["notebook"] == native["notebook"] == players["prior"]
        assert dict(old, notebook=players["trial"]) == new and old["first"]["frame"] == frame
        assert old["report"] == native["report"] == digest(prior / f"pair{index}-trial.json")
        assert native["decoder"] == decoder and native["same"] == 1199 and native["first"] is None
    return retained


def freeze(bench, root):
    prior = bench / "maze-wall-waits"
    previous = read(prior / "freeze.json")
    players = dict(parent=previous["notebooks"]["parent"], prior=previous["notebooks"]["trial"],
                   trial=read(root / "build.json")["notebook"])
    assert len(set(players.values())) == 3
    release(root, players)
    changes = controls(prior, root, players)
    reports = ["build.json", "imports.json", "checks/qualification.json", "trial-reserve.json",
               "trial-wait.json", "prior-exit.json", "trial-exit.json", "previous.json"]
    retained = replays(prior, root, players, reports)
    helpers = dict(previous["helpers"])
    for name, value in helpers.items():
        assert digest(bench / name) == value
    for name in ("compare.py", "transfer.py", "test_wait.py", "freeze.json",
                 "trial-reserve.json", "trial-wait.json"):
        path = "maze-wall-waits/" + name
        helpers[path] = digest(bench / path)
    scripts = ("opening-timing.patch", "test_exit.py", "policy.py", "register.py")
    board = dict(day="2032-04-08", salt="maze-wall-waits-8237553413", seed=1432722409,
                 seconds=240, decisions=1199, receipts=1198, first_changed_frame=820,
                 old="ArrowLeft", new="ArrowRight", prior_peak=66, minimum_peak=67,
                 catch_floor=6, charge_gain=10, food_gain=1, arrival_floor=7, same_attempt=True)
    transfer = dict(previous["transfer"], salt="maze-flower-exit-{comment}",
                    dates="2033-01-01 plus ((comment + 89 * index) % 365) days for index 0..3")
    return dict(notebooks=players, helpers=helpers, scripts={k: digest(HERE / k) for k in scripts},
                reports={k: digest(root / k) for k in reports}, controlled_changes=changes,
                retained=retained, board=board, transfer=transfer, errors_allowed=0, missing_allowed=0,
                technical_retries=1)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("bench", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(freeze(args.bench, args.root), indent=2, allow_nan=False))
