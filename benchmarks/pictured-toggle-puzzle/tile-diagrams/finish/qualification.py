"""Check every registered tile game and both frozen notebooks on the four public games."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory

from check_external import check as external_games

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[2]
check_practice = runpy.run_path(str(HERE.parents[1] / "check_practice.py"))["check"]
compare = runpy.run_path(str(HERE.parents[1] / "compare_practice.py"))["compare"]
participant_health = runpy.run_path(
    str(BENCHMARKS / "submission-output/submission_output.py")
)["participant_health"]


def read(path):
    return json.loads(path.read_bytes())


def ordinary(folder, role):
    ids = HERE / "circuit-identities.json"
    registered = read(ids)
    proof = read(folder / "participant.json")
    raw = gzip.decompress((folder / "practice.json.gz").read_bytes())
    run = json.loads(raw)
    assert proof["practice_sha256"] == sha256(raw).hexdigest()
    assert proof["notebook"] == run["notebook_sha256"] == registered[role]
    assert (
        proof["modules"]["agent.py"]
        == run["source_sha256"]
        == registered[role + "_agent"]
    )
    assert proof["modules"].get("tile_toggle.py") == (
        registered["module"] if role == "candidate" else None
    )
    assert (
        proof["submission_sha256"]
        == sha256((folder / "submission.parquet").read_bytes()).hexdigest()
    )
    # The shared practice auditor takes the participant under its candidate key.
    with TemporaryDirectory() as temporary:
        identity = Path(temporary) / "participant.json"
        identity.write_text(
            json.dumps(
                {
                    "candidate": registered[role],
                    "candidate_agent": registered[role + "_agent"],
                    "module": proof["modules"].get("tile_toggle.py"),
                }
            )
        )
        audit = check_practice(folder, identity)
    summary = audit["games"]
    summary["timed_gaps"] = audit["timed_gaps"]
    summary["participant"] = participant_health(folder / "server.log")
    summary["clean"] = summary["clean"] and summary["participant"]["clean"]
    return summary


def verify():
    external = external_games()
    assert external == read(HERE / "external.json")
    identities = read(HERE / "circuit-identities.json")
    builds = read(HERE / "builds.json")
    assert builds["rebuilt_notebook"] == identities["candidate"]
    hosts = {}
    for host in ("mac", "linux"):
        parent, candidate = (HERE / f"{host}-{r}" for r in ("selected", "guarded"))
        assert read(parent / "runtime.json") == read(candidate / "runtime.json")
        current, trial = ordinary(parent, "selected"), ordinary(candidate, "candidate")
        matched = compare(parent, candidate)
        games = {}
        for name, old in current["games"].items():
            new = trial["games"][name]
            assert (old["seed"], old["unit"], old["lower_bound"]) == (
                new["seed"],
                new["unit"],
                new["lower_bound"],
            )
            same = matched["games"][name]
            games[name] = {
                "selected": old["value"],
                "guarded": new["value"],
                "unit": new["unit"],
                "lower_bound": new["lower_bound"],
                "selected_turns": old["delivered"],
                "guarded_turns": new["delivered"],
                "same_pictures": same["same_game_picture"],
                "same_controls_on_same_pictures": same["same_control_on_same_picture"],
                "selected_missing": old["missing"],
                "guarded_missing": new["missing"],
            }
        same_or_better = all(g["guarded"] >= g["selected"] for g in games.values())
        log = (HERE / (host + "-suite.txt")).read_text().strip()
        found = re.findall(r"^Ran (\d+) tests? in ", log, re.MULTILINE)
        assert len(found) == 1 and log.splitlines()[-1] == "OK"
        tests = int(found[0])
        assert (
            builds["host_notebooks"][host] == identities["candidate"] and tests >= 382
        )
        every_turn = current["delivered"] == trial["delivered"] == 596
        hosts[host] = {
            "games": games,
            "selected_clean": current["clean"],
            "guarded_clean": trial["clean"],
            "selected_delivered": current["delivered"],
            "guarded_delivered": trial["delivered"],
            "all_game_turns": [current["delivered"], trial["delivered"]],
            "tests": tests,
            "selected_timed_gaps": current["timed_gaps"],
            "guarded_timed_gaps": trial["timed_gaps"],
            "all_pictured_outcomes_met": same_or_better,
            "qualified": every_turn
            and current["clean"]
            and trial["clean"]
            and same_or_better,
        }
    criteria = dict(external["gates"])
    criteria.update(
        {host + "_public_games": info["qualified"] for host, info in hosts.items()}
    )
    return {
        "parent": identities["selected"],
        "candidate": identities["candidate"],
        "criteria": criteria,
        "hosts": hosts,
        "selection_supported": all(criteria.values()),
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
