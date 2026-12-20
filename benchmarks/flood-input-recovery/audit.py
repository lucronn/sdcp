"""Rebuild the player and reconcile the independent puzzle and organizer observations."""

from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory

from board_results import games as boards
from build_trial import HERE, PARENT, build

BENCH = HERE.parent
PUZZLE = BENCH / "pictured-toggle-puzzle"
STOCK = BENCH / "submission-output"
CONTROL = PARENT.parent


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stock(candidate, *, study=HERE):
    folder = study / "retained-stock"
    origin = read(STOCK / "public-roster/linux/kit.json")
    expected = dict(origin, **{"rehearse.py": digest(STOCK / "rehearse.py")})
    assert (
        read(folder / "kit.json") == expected and expected["verified_game_assets"] == 62
    )
    entry = runpy.run_path(str(STOCK / "current-trail/check_entry.py"))["check"](
        folder, study, seconds=6
    )
    assert read(folder / "notebook.json")["code_cells"] == [
        c["id"] for c in read(candidate)["cells"] if c["cell_type"] == "code"
    ]
    health = runpy.run_path(str(STOCK / "submission_output.py"))["participant_health"]
    return dict(
        entry, clean_participant=health(folder / "participant/process.log")["clean"]
    )


def qualification():
    ids = read(HERE / "identity.json")
    result = boards()
    assert result == read(HERE / "boards.json")
    criteria = dict(result["criteria"])
    replayed = {
        case: dict(turns=data["observations"], digest=data["action_digest"])
        for case, data in result["games"].items()
    }
    for platform in ("mac", "linux"):
        assert read(HERE / (platform + "-replays.json")) == replayed
    previous = read(CONTROL / "qualification.json")
    assert previous["candidate"] == ids["parent"] and previous["selection_supported"]
    expect = read(HERE / "builds.json")
    games = runpy.run_path(str(PUZZLE / "check_practice.py"))["check_saved_notebook"]
    hosts = {}
    with TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "candidate.ipynb"
        assert (
            build(candidate) == ids and digest(candidate) == expect["rebuilt_notebook"]
        )
        stock_run = stock(candidate)
        criteria["stock_sdk"] = (
            stock_run["replies"] == 29 and stock_run["clean_participant"]
        )
        for host in ("mac", "linux"):
            a, b = CONTROL / (host + "-public"), HERE / (host + "-public")
            for location in (CONTROL, HERE):
                assert read(location / (host + "-public-exit.json")) == dict(
                    case=host + "-public", exit=0
                )
            assert read(a / "runtime.json") == read(b / "runtime.json")
            base, base_health, base_gaps = games(a, ids, "parent", PARENT)
            trial, trial_health, trial_gaps = games(b, ids, "candidate", candidate)
            turns = [base["delivered"], trial["delivered"]]
            assert turns[0] == previous["hosts"][host]["all_game_turns"][1]
            outcomes = {}
            assert base["games"].keys() == trial["games"].keys()
            for name, old in base["games"].items():
                new = trial["games"][name]
                assert (old["seed"], old["lower_bound"], old["unit"]) == (
                    new["seed"],
                    new["lower_bound"],
                    new["unit"],
                )
                assert old["value"] == previous["hosts"][host]["outcomes"][name][1]
                outcomes[name] = [old["value"], new["value"]]
            suite = (HERE / (host + "-suite.txt")).read_text().strip()
            tests = int(re.search(r"Ran (\d+) tests? in ", suite).group(1))
            native = read(HERE / (host + "-native.json"))
            assert (
                native["registry"],
                native["native_notebook"],
                native["native_agent"],
                native["native_builder"],
            ) == (
                ids["parent"],
                ids["candidate"],
                ids["agent"],
                expect["builder_after"],
            )
            criteria[host + "_source_suite"] = tests == 406 and suite.endswith("OK")
            criteria[host + "_delivery"] = bool(
                base_health
                and trial_health
                and base["clean"]
                and trial["clean"]
                and turns == [596, 596]
            )
            criteria[host + "_outcomes"] = all(y >= x for x, y in outcomes.values())
            hosts[host] = dict(
                tests=tests,
                all_game_turns=turns,
                outcomes=outcomes,
                baseline_gaps=base_gaps,
                trial_gaps=trial_gaps,
            )
    return dict(
        parent=ids["parent"],
        candidate=ids["candidate"],
        criteria=criteria,
        hosts=hosts,
        stock=stock_run,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(qualification(), indent=2))
