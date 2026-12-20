"""Check the rebuilt participant, real puzzle decisions, input receipts and public games."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import runpy
import tarfile
from tempfile import TemporaryDirectory

from build_trial import HERE, PARENT, build
from fresh_game import verify as fresh_game
from replay_boards import ARCHIVES

BENCH = HERE.parents[3]
CONTROL = PARENT.parent
PUZZLE = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def games(folder, ids, role, book):
    checker = runpy.run_path(str(PUZZLE / "check_practice.py"))["check"]
    health = runpy.run_path(str(BENCH / "submission-output/submission_output.py"))[
        "participant_health"
    ]
    practice = json.loads(gzip.decompress((folder / "practice.json.gz").read_bytes()))
    assert (
        practice["practice_date"] == "2026-07-23"
        and practice["practice_request_builder"] == "reuse-tool-catalog"
    )
    assert all(ep["game_s"] == 30 for ep in practice["episodes"])
    modules = {}
    for cell in read(book)["cells"]:
        source = "".join(cell["source"])
        if source.startswith("%%writefile "):
            filename, code = source.removeprefix("%%writefile ").split("\n", 1)
            modules[filename] = sha256(code.encode()).hexdigest()
    bound = read(folder / "participant.json")
    assert bound["notebook"] == practice["notebook_sha256"] == ids[role] == digest(book)
    assert bound["modules"] == modules and modules["agent.py"] == ids[role + "_agent"]
    current = {
        "candidate": ids[role],
        "candidate_agent": ids[role + "_agent"],
        "module": modules.get("tile_toggle.py"),
    }
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "participant.json"
        file.write_text(json.dumps(current))
        audit = checker(folder, file)
    r = audit["games"]
    return r, health(folder / "server.log")["clean"], audit["timed_gaps"]


def replay_record(folder, rec, role, identity):
    with tarfile.open(folder / "take1.tar.gz") as tape:
        rows = [json.loads(line) for line in tape.extractfile("take1/turns.jsonl")]
        raw = []
        verified = set()
        for row in rows:
            key = row["image"]
            if key not in verified:
                assert (
                    sha256(
                        tape.extractfile("take1/pictures/" + key + ".jpg").read()
                    ).hexdigest()
                    == key
                )
                verified.add(key)
            action = ["skip", {}] if role == "parent" else [row["tool"], row["params"]]
            raw.append([row["frame"], key, *action])
            if role == "parent" and row["tool"] == "click":
                break
    return rec == dict(
        notebook=identity[role],
        turns=len(raw),
        clicks=sum(x[2] == "click" for x in raw),
        first=raw[0],
        last=raw[-1],
        digest=sha256(
            json.dumps(raw, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest(),
    )


def qualification():
    ids = read(HERE / "identity.json")
    fresh = fresh_game()
    assert fresh == read(HERE / "fresh-result.json")
    replays = read(HERE / "participant-replays.json")
    archives = [
        replay_record(HERE.parent / name, replays[name], "candidate", ids)
        for name in ARCHIVES
    ]
    controls = replay_record(
        HERE / "fresh-random", replays["fresh-current"], "parent", ids
    )
    new = replay_record(HERE / "fresh-random", replays["fresh-trial"], "candidate", ids)
    criteria = dict(
        earlier_guarded_games=all(archives),
        fresh_replayed=new,
        fresh_finished=fresh["exit"] == 0
        and fresh["completed"]
        and fresh["last_picture_lit"] == 25,
        physical_counter=fresh["displayed_moves"] == fresh["clicks"] <= 25,
        first_use_forecasts=fresh["matched"] == fresh["first_use_forecasts"] > 0,
    )
    hosts = {}
    previous = read(CONTROL / "qualification.json")
    assert previous["candidate"] == ids["parent"] and previous["selection_supported"]
    expected = read(HERE / "builds.json")
    with TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "candidate.ipynb"
        assert (
            build(candidate) == ids
            and digest(candidate) == expected["rebuilt_notebook"]
        )
        for host in ("mac", "linux"):
            replay_host = read(HERE / (host + "-replay.json"))
            assert replay_host["system"] == {"mac": "Darwin", "linux": "Linux"}[host]
            assert replay_host["replay_sha256"] == digest(
                HERE / "participant-replays.json"
            )
            assert re.fullmatch(r"[0-9a-f]{64}", replay_host["action_protocol"])
            a, b = CONTROL / (host + "-public"), HERE / (host + "-public")
            for parent in (CONTROL, HERE):
                assert read(parent / (host + "-public-exit.json")) == dict(
                    case=host + "-public", exit=0
                )
            assert read(a / "runtime.json") == read(b / "runtime.json")
            base, base_health, base_gaps = games(a, ids, "parent", PARENT)
            trial, trial_health, gaps = games(b, ids, "candidate", candidate)
            turns = [base["delivered"], trial["delivered"]]
            assert turns[0] == previous["hosts"][host]["all_game_turns"][1]
            compare = runpy.run_path(str(PUZZLE / "compare_practice.py"))["compare"](
                a, b
            )
            assert (
                compare["selected_notebook"] == ids["parent"]
                and compare["trial_notebook"] == ids["candidate"]
            )
            outcomes = {}
            for name, old in base["games"].items():
                current = trial["games"][name]
                assert (old["seed"], old["lower_bound"], old["unit"]) == (
                    current["seed"],
                    current["lower_bound"],
                    current["unit"],
                )
                assert old["value"] == previous["hosts"][host]["outcomes"][name][1]
                outcomes[name] = [old["value"], current["value"]]
            suite = (HERE / (host + "-suite.txt")).read_text().strip()
            count = int(re.search(r"Ran (\d+) tests? in ", suite).group(1))
            native = read(HERE / (host + "-native.json"))
            assert (
                native["native_notebook"] == ids["candidate"]
                and native["native_agent"] == ids["agent"]
                and native["native_builder"] == expected["builder_after"]
            )
            criteria[host + "_source_suite"] = count == 402 and suite.endswith("OK")
            criteria[host + "_delivery"] = (
                base_health
                and trial_health
                and base["clean"]
                and trial["clean"]
                and turns == [596, 596]
            )
            criteria[host + "_outcomes"] = all(y >= x for x, y in outcomes.values())
            hosts[host] = dict(
                tests=count,
                all_game_turns=turns,
                outcomes=outcomes,
                pictured_comparison=compare["games"],
                baseline_gaps=base_gaps,
                trial_gaps=gaps,
            )
    assert controls, (
        "Installed notebook opening report differs from its two recorded waits"
    )
    return dict(
        parent=ids["parent"],
        candidate=ids["candidate"],
        criteria=criteria,
        hosts=hosts,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(qualification(), indent=2))
