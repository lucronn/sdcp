"""Rebuild the released participant and check its four-game stock gateway result."""

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
RELEASE = "4c5b789174c7610f1f62341aa4bd2ec07d57ac10d6e5ba597a48a285d392af4a"
ROSTER = Path("benchmarks/submission-output/public-roster")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_participant(repo, data):
    release = repo / "benchmarks/maze-last-return"
    earlier = repo / ROSTER / "owned-reader"
    identity = read(release / "identity.json")
    decision = read(release / "selection.json")
    note = read(data / "notebook.json")
    entry = read(data / "participant/entry.json")
    listener = read(data / "participant/listening.json")
    require(decision["selected"] and decision["after"] == RELEASE, "Release selection differs")
    require(all(row["notebook_sha256"] == RELEASE for row in (note, entry, listener)),
            "Notebook identities differ between the launcher, participant and listener")
    require(entry["pid"] == listener["pid"] and entry["pid"] > 0 and 0 < listener["port"] < 65536,
            "Participant and listener disagree")
    require(note["launcher_sha256"] == sha(earlier / "rehearse_local_stock.py"), "Launcher differs")
    kit = read(data / "kit.json")
    require(kit == read(earlier / "mac/kit.json"), "Organizer files differ")
    require(kit["games.json"] == sha(repo / ROSTER / "games.json"), "Game registry differs")
    require(note["organizer_zip_sha256"] == read(earlier / "mac/notebook.json")["organizer_zip_sha256"],
            "Organizer archive differs")

    package = release / "practice-source.tar.gz"
    require(sha(package) == identity[package.name]["sha256"], "Release source archive differs")
    with TemporaryDirectory() as temp:
        files = Path(temp)
        with tarfile.open(package) as archive:
            archive.extractall(files, filter="data")
        require(note["practice_runner_sha256"] == sha(files / "practice_notebook.py"),
                "Participant runner differs")
        built = files / "release.ipynb"
        subprocess.run([sys.executable, "build_submission.py", str(built)], cwd=files, check=True)
        require(sha(built) == RELEASE == identity["rebuilt.ipynb"]["sha256"], "Notebook rebuild differs")
        cells = [cell for cell in read(built)["cells"] if cell["cell_type"] == "code"]
        require(note["code_cells"] == [cell["id"] for cell in cells], "Executed cell list differs")
        agent, = [cell for cell in cells if cell["id"] == "agent"]
        code = "".join(agent["source"]).removeprefix("%%writefile agent.py\n").encode()
        require(hashlib.sha256(code).hexdigest() == entry["agent_sha256"] == sha(files / "agent.py"),
                "Loaded player differs")
        require(entry["compiled_helpers"] == identity["native_helpers"], "Compiled helper list differs")
    return {
        "notebook_sha256": RELEASE,
        "organizer_zip_sha256": note["organizer_zip_sha256"],
        "verified_organizer_assets": kit["verified_game_assets"],
    }


def check_games(repo, data):
    module = importlib.util.spec_from_file_location("owned_roster", repo / ROSTER / "owned-reader/verify.py")
    original = importlib.util.module_from_spec(module)
    module.loader.exec_module(original)
    status = read(data / "gateway/process.json")
    report = original.games(data, read(repo / ROSTER / "games.json"))
    games = report["games"]
    require(len(games) == 4 and all(g["requested_s"] == 600 and g["scheduled_decisions"] == 2999
                                    for g in games), "Unexpected public game schedule")
    schedule_ok = status["schedule_overrides"] == {} and status["elapsed_s"] > 0
    report["qualified"] = report["qualified"] and status["exit_code"] == 0 and schedule_ok
    report["process"] = status
    for g in games:
        count = g["applied_replies"]
        g["unapplied_decisions"] = None if count is None else g["scheduled_decisions"] - count
    def total(field):
        counts = [g[field] for g in games]
        return None if None in counts else sum(counts)
    report["totals"] = {
        field: total(field) for field in ("game_s", "scheduled_decisions", "applied_replies",
                                           "unapplied_decisions", "legal_skips", "other_applied")
    }
    report["score_readings"] = dict(sorted(Counter(g["reading"] for g in games).items()))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=HERE.parents[3])
    parser.add_argument("--data", type=Path, default=HERE / "mac")
    args = parser.parse_args()
    result = check_participant(args.repository, args.data)
    result["mac"] = check_games(args.repository, args.data)
    print(json.dumps(result, indent=2, allow_nan=False))
