"""Play the two frozen notebooks once on the same Linux worker, then check their receipts."""

from argparse import ArgumentParser
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
import shutil

from measure_circuits import (
    GAMES,
    REFERENCE,
    clock_clean,
    compare_circuits,
    lines,
    read,
    read_circuit,
    timeline,
)
from retain_circuits import retain
from run_circuits import HERE, PINS, SLOTS, digest, play, stage_notebooks

PAIR = SLOTS[:2]
HOSTED = HERE.parents[2] / "submission-output/public-roster/hosted-linux"


def play_linux(root):
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    kit = root / "kit"
    pins = read(HOSTED / "inputs.json")
    assert pins["official_zip_sha256"] == PINS["organizer"]
    spec = spec_from_file_location("organizer_staging", HOSTED / "prepare.py")
    staging = module_from_spec(spec)
    spec.loader.exec_module(staging)
    staging.stage_kit(kit, pins)
    assert all(digest(kit / path) == value for path, value in pins["files"].items())
    record = dict(
        official_zip=pins["official_zip_sha256"],
        kit_commit=pins["commit"],
        verified_files=len(pins["files"]),
        game_assets=sum(f.startswith("assets/") for f in pins["files"]),
        github_run=os.environ.get("GITHUB_RUN_ID"),
        github_attempt=os.environ.get("GITHUB_RUN_ATTEMPT"),
        github_revision=os.environ.get("GITHUB_SHA"),
    )
    (root / "kit.json").write_text(json.dumps(record, indent=2) + "\n")
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(kit), os.environ.get("PYTHONPATH")))
    )
    study = root / "study"
    stage_notebooks(study)
    play(study, kit, PAIR)
    proof = root / "proof"
    retain(study, proof, PAIR)
    shutil.copyfile(root / "kit.json", proof / "kit.json")
    (proof / "results.json").write_text(json.dumps(score(proof), indent=2) + "\n")


def score(root):
    schedule = lines(root / "schedule.jsonl")
    assert len(schedule) == len(PAIR) * 2
    assert all(
        a["monotonic_ns"] < b["monotonic_ns"]
        and datetime.fromisoformat(a["utc"]) <= datetime.fromisoformat(b["utc"])
        for a, b in zip(schedule, schedule[1:])
    )
    host = read(root / "host.json")
    assert (host["system"], host["arch"]) == ("Linux", "x86_64")
    kit = read(root / "kit.json")
    pins = read(HOSTED / "inputs.json")
    assert (
        kit["official_zip"] == PINS["organizer"] and kit["kit_commit"] == pins["commit"]
    )
    assert kit["verified_files"] == len(pins["files"])
    assert kit["game_assets"] == sum(k.startswith("assets/") for k in pins["files"])
    tests = (root / "packaged-tests.txt").read_text()
    assert (
        "Ran 549 tests" in tests
        and "skipped" not in tests
        and tests.rstrip().endswith("OK")
    )
    circuits = {role: read_circuit(root / slot, PINS[role]) for slot, role, _ in PAIR}
    matched = compare_circuits(circuits["released"], circuits["trial"])
    reports, sessions = {}, set()
    for i, (slot, role, _) in enumerate(PAIR):
        start, finish = schedule[2 * i : 2 * i + 2]
        assert (
            start["event"],
            finish["event"],
            start["slot"],
            finish["slot"],
            finish["status"],
        ) == ("start", "finish", slot, slot, 0)
        assert (
            start["role"] == role
            and start["clocks"]
            and start["notebook"] == PINS[role]
        )
        folder = root / slot
        listener = read(folder / "listener.json")
        assert listener["notebook_sha256"] == PINS[role]
        session = listener["profile_clock"]["session"]
        assert session and session not in sessions
        sessions.add(session)
        practice = read(folder / "practice.json")
        previous = REFERENCE if role == "released" else HERE.parent / "stock"
        source = read(previous / "practice.json")["source_sha256"]
        assert practice["source_sha256"] == source
        assert all(e["source_sha256"] == source for e in practice["episodes"])
        assert (
            practice["practice_request_builder"] == "reuse-tool-catalog"
            and "practice_seed_salt" not in practice
        )
        raw = read(folder / "gga_run_details.json")["per_game_results"]
        by_game = {}
        for game, record in zip(GAMES, raw, strict=True):
            assert record["render_stats"]["headless"] is True
            rows, meta = circuits[role][game]
            assert meta["seed"] == circuits["released"][game][1]["seed"]
            timing = timeline(
                rows, circuits["released"][game][0], folder / game, session
            )
            clean = (
                meta["clean"]
                and clock_clean(record)
                and record["picture_stats"]["drawn"] == 600
                and record["elapsed_s"] == 30
            )
            by_game[game] = dict(
                timing=timing,
                clean=clean,
                picture=meta["value"],
                unit=meta["unit"],
                drawn=record["picture_stats"]["drawn"],
                game_s=record["elapsed_s"],
                saved_score=meta["normalized_score"],
                organizer_score=meta["organizer_score"],
            )
        reports[role] = by_game
    return dict(
        games=reports,
        paired={
            game: {
                key: row[key]
                for key in ("qualifies", "matching_controls", "matching_pictures")
            }
            for game, row in matched.items()
        },
        matched=all(row["qualifies"] for row in matched.values())
        and all(g["clean"] for games in reports.values() for g in games.values()),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("play", "check"))
    cli.add_argument("root", type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if args.operation == "play":
        play_linux(args.root)
    else:
        result = score(args.root)
        assert result == read(args.root / "results.json")
        for role, games in result["games"].items():
            print(
                role, {g: v["timing"]["observed"] for g, v in games.items()}, flush=True
            )
        print("Both complete circuits matched:", result["matched"], flush=True)
