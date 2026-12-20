"""Compare stock public game receipts to the organizer's published roster and native server log."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "current-trail"))
from check_entry import audit_file, entry_modes, read

STUDY = BENCH / "growing-trail/vacated"


def earlier_runs():
    registry = HERE / "games.json"
    reports = {}
    for label, folder in (
        ("short_race", STUDY / "stock-entry/gateway"),
        ("previous_short_race", HERE.parent / "current-trail/gateway"),
        ("short_circuit", HERE.parent / "records/previous-circuit"),
    ):
        race = label != "short_circuit"
        player_log = folder.parent / "participant/process.log" if race else None
        report = audit_file(
            folder / "submission.parquet", registry=registry, participant_log=player_log
        )
        assert not report["complete"] and not report["unexpected_games"]
        missing = [g["game_id"] for g in report["games"] if g["steps"] is None]
        played = {
            g["game_id"]: g["elapsed_s"]
            for g in report["games"]
            if g["steps"] is not None
        }
        assert len(missing) == (3 if race else 0) and set(played.values()) == {30}
        assert all(g["expected_s"] == 600 and g["problems"] for g in report["games"])
        reports[label] = dict(
            complete=report["complete"], missing=missing, actual_game_seconds=played
        )
        for g in report["games"]:
            if g["game_id"] in played:
                assert (
                    g["played_grid_points"] == 149 and g["unplayed_grid_points"] == 2850
                )
                assert g["unanswered"] == 149 - g["replies"]
        reports[label]["unanswered_during_play"] = {
            g["game_id"]: g["unanswered"]
            for g in report["games"]
            if g["game_id"] in played
        }
        if race:
            assert report["participant"] == dict(
                loaded_agents=1, callback_errors=0, clean=True
            )
            reports[label]["participant"] = report["participant"]
    maze = {}
    identity = read(STUDY / "identity.json")["candidate"]
    for host in ("linux", "mac"):
        with tarfile.open(STUDY / f"{host}-trial.tar.xz") as archive:
            assert json.load(archive.extractfile("served.json"))["notebook"] == identity
            details = json.load(archive.extractfile("gga_run_details.json"))
        (game,) = (g for g in details["per_game_results"] if g["game_id"] == "blarglike")
        render = game["render_stats"]
        assert game["status"] == "ok" and game["elapsed_s"] == render["game_s"] == 30
        assert render["wall_capped_s"] is None
        maze[host] = dict(
            seed=game["seed"], replies=game["steps"], game_s=render["game_s"],
            episode_wall_s=render["episode_wall_s"], speed=render["speed"],
            wall_allowance_s=render["wall_s"],
        )
    assert maze["linux"]["seed"] == maze["mac"]["seed"]
    reports["selected_practice_maze"] = maze
    return reports


def stock(folder=HERE / "linux", *, launcher=HERE / "rehearse-20261219.py"):
    notebook, modes, provenance = entry_modes(folder, STUDY)
    assert read(folder / "gateway/result.json") == {"Succeeded": True}
    registry = HERE / "games.json"
    build = read(folder / "kit.json")
    assert build["games.json"] == sha256(registry.read_bytes()).hexdigest()
    assert (
        build["rehearse.py"]
        == sha256(launcher.read_bytes()).hexdigest()
    )
    assert build["verified_game_assets"] > 0
    report = audit_file(
        folder / "gateway/submission.parquet",
        registry=registry,
        participant_log=folder / "participant/process.log",
    )
    details = read(folder / "gateway/gga_run_details.json")
    order = [r["game_id"] for r in details["per_game_results"]]
    gateway_log = (folder / "gateway/process.log").read_text()
    started = re.findall(r"^\[GGA\] Game (\d+)/(\d+): (\w+) \(", gateway_log, re.M)
    positions = [int(i) for i, _, _ in started]
    assert positions == sorted(set(positions))
    assert all(
        1 <= int(i) <= len(order)
        and order[int(i) - 1] == name
        and int(total) == len(order)
        for i, total, name in started
    )
    if report["complete"]:
        assert positions == list(range(1, len(order) + 1))
    assert "[GGA Gateway] Evaluation complete" in gateway_log
    played = {r["game_id"]: r for r in details["per_game_results"]}
    for row in report["games"]:
        if row["game_id"] in played:
            game = played[row["game_id"]]
            row["seed"] = game.get("seed")
            cadence = game.get("cadence_stats") or {}
            if (
                row["replies"] is not None
                and "skipped" in cadence
                and row["refused"] is not None
            ):
                assert 0 <= cadence["skipped"] + row["refused"] <= row["replies"]
                row["legal_skips"] = cadence["skipped"]
                row["accepted_non_skips"] = (
                    row["replies"] - row["refused"] - cadence["skipped"]
                )
            render = game.get("render_stats") or {}
            row["episode_wall_s"] = render.get("episode_wall_s")
            row["game_seconds_per_wall_second"] = render.get("speed")
            row["wall_allowance_s"] = render.get("wall_s")
            row["relaunches"] = cadence.get("relaunches")
            row["input_timeouts"] = render.get("input_timeouts")
            row["picture_stats"] = game.get("picture_stats")
            for key in ("first_attempt", "crashed_twice", "replay"):
                if key in game:
                    row[key] = game[key]
    return dict(
        notebook=notebook["sha256"],
        modes=modes,
        public_harness=provenance["harness_commit"],
        game_order=order,
        started_games=[name for _, _, name in started],
        **report,
    )


def installed():
    directory = HERE / "install"
    files = {
        "submission_output.py": HERE.parent / "submission_output.py",
        "tests/test_public_roster.py": HERE / "test_public_roster.py",
    }
    hashes = {
        name: sha256(path.read_bytes()).hexdigest() for name, path in files.items()
    }
    suites = {}
    for host, log in (("mac", "mac-suite.txt"), ("linux", "linux-native-suite.txt")):
        assert read(directory / f"{host}-installed.json") == hashes
        suite = (directory / log).read_text()
        match = re.search(r"^Ran (\d+) tests? in [\d.]+s\s+OK\s*\Z", suite, re.M)
        assert match is not None, f"Incomplete test result in {log}"
        suites[host] = int(match[1])
    original = HERE / "linux"
    audit = audit_file(
        original / "gateway/submission.parquet",
        registry=HERE / "games.json",
        participant_log=original / "participant/process.log",
    )
    assert audit == read(directory / "linux-native-audit.json")
    exit_code = int((directory / "linux-audit-exit.txt").read_text())
    assert exit_code == (0 if audit["complete"] else 1)
    return dict(
        files=hashes, tests=suites, full_roster_complete=audit["complete"],
        linux_cli_exit_code=exit_code,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.set_defaults(check=stock)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--earlier",
        action="store_const",
        dest="check",
        const=earlier_runs,
        help="Check the archived single race and 30-second circuit.",
    )
    modes.add_argument(
        "--installed",
        action="store_const",
        dest="check",
        const=installed,
        help="Check both project installations.",
    )
    print(json.dumps(parser.parse_args().check(), indent=2))
