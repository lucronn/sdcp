"""Run and verify the two native hosts' ordinary and timed four-game circuits."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
QUAL = HERE.parents[6] / "qualification"
REFERENCE = HERE.parent / "four-games"
MODES = ("ordinary", "profiled")


def read(path):
    return json.loads(path.read_bytes())


def play(host, project, kit, book, suite, work, tools):
    ids = read(HERE / "identity.json")
    build = read(suite / "result.json")
    assert build["notebook"] == ids["candidate"] == sha256(book.read_bytes()).hexdigest()
    assert build["agent"] == ids["agent_sha256"] and build["builder_matches"]
    assert build["system"] == {"mac": "Darwin", "linux": "Linux"}[host]
    work.mkdir(parents=True, exist_ok=True)
    for mode in MODES:
        run_path(str(tools / "run.py"))["run_job"](
            project, kit, work, host, mode, "candidate", {"candidate": book},
            profiled=mode == "profiled", expected_notebook=ids["candidate"])
        run_path(str(tools / "collect.py"))["collect"](
            work, work / "records", tools.parents[1] / "unfamiliar-paddle/pack.py", [mode])


def verify(folder):
    shared = run_path(str(REFERENCE / "check.py"))
    checks = shared["CHECKS"]
    ids = read(HERE / "identity.json")
    installed = read(HERE.parent / "mac-build.json")["active"]
    tested = dict(candidate=ids["candidate"], candidate_agent=ids["agent_sha256"])
    result = {}
    for host in ("mac", "linux"):
        baseline, _ = checks["circuit"](checks["ROTATION"] / f"{host}-trial.tar.xz", installed)
        end = 0
        result[host] = {}
        for mode in MODES:
            records = folder / host
            job = read(records / (mode + ".job.json"))
            assert (job["host"], job["role"], job["slot"], job["notebook"]) == (host, "candidate", mode, ids["candidate"])
            assert end < job["start_ns"] < job["end_ns"]
            end = job["end_ns"]
            summary, rows = checks["ordinary_mode"](records, mode, tested, baseline)
            files = checks["contents"](records / (mode + ".tar.xz"))
            episodes = {e["game_id"]: e for e in json.loads(files["gga_run_details.json"])["per_game_results"]}
            assert set(rows) == set(episodes) == set(shared["GAMES"])
            games = {}
            for game in shared["GAMES"]:
                entry, episode = summary["games"][game], episodes[game]
                delivery = episode["cadence_stats"]
                errors = dict(participant=entry["errors"], acknowledgements=entry["bad_acknowledgements"],
                              refused_in_ledger=entry["refused"], dropped_in_ledger=entry["dropped"],
                              action=episode["action_errors"], dropped_in_episode=episode["dropped"],
                              refused=delivery["refused"], dropped=delivery["dropped"], replaced=delivery["replaced"])
                clean = entry["clean_controls"] and not any(errors.values())
                proof = shared["REREAD"](game, files, rows[game], entry["outcome"])
                games[game] = dict(outcome=entry["outcome"], target=entry["selected_outcome"],
                                   delivered=entry["turns"], missing=entry["missing_frames"],
                                   control_errors=errors, pictures=proof,
                                   passed=entry["passed"] and clean and entry["turns"] == 149)
                if mode == "profiled":
                    samples = shared["events"](files, game, rows[game]).values()
                    games[game]["cpu"] = shared["summarize"](s["agent_thread_cpu_ns"] for s in samples)
                else:
                    assert f"games/{game}/decision-timings.jsonl" not in files
            result[host][mode] = dict(passed=summary["passed"] and job["exit"] == 0 and all(
                g["passed"] for g in games.values()), games=games)
    modes = [m for host in result.values() for m in host.values()]
    return dict(notebook=ids["candidate"], installed=installed, hosts=result,
                passed=all(m["passed"] for m in modes), scheduled=16*149,
                delivered=sum(g["delivered"] for m in modes for g in m["games"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    start = modes.add_parser("play")
    start.add_argument("host", choices=("mac", "linux"))
    for name in ("project", "kit", "book", "suite", "work"):
        start.add_argument(name, type=lambda s: Path(s).resolve())
    start.add_argument("--tools", type=Path, default=QUAL)
    check = modes.add_parser("check")
    check.add_argument("--folder", type=Path, default=HERE)
    args = vars(parser.parse_args())
    if args.pop("command") == "play":
        play(**args)
    else:
        print(json.dumps(verify(**args), indent=2))
