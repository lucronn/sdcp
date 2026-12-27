"""Play two paired starter circuits, or verify the receipts from a saved run."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import PARENT

DATES = {"feb03": "2032-02-03", "feb13": "2032-02-13"}
GAMES = {"off_line", "blarglike", "asteroid_capitalist", "cavebots"}


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def check_circuit(directory, date, salt, trial, baseline):
    comparison = read(directory / "comparison/comparison.json")
    assert comparison["driver_notebook"] == trial and comparison["comparison_notebook"] == baseline
    assert comparison["status"] == "matched_observations" and comparison["first_stop"] is None
    witness = rows(directory / "comparison/turns.jsonl")
    assert len(witness) == comparison["observed"] == comparison["matched_prefix"] == 596
    request_hashes = {row["request_sha256"] for row in witness}
    assert len(request_hashes) == 596 and all(len(bytes.fromhex(h)) == 32 for h in request_hashes)
    circuit = read(directory / "practice.json")
    assert circuit["practice_date"] == date and circuit["practice_seed_salt"] == salt
    assert len(circuit["episodes"]) == 4 and set(circuit["game_order"]) == GAMES
    scores = pl.read_parquet(directory / "submission.parquet").to_dicts()
    details = read(directory / "gga_run_details.json")["per_game_results"]
    assert len(details) == len(scores) == 4
    official = {row["game_id"]: row for row in details}
    assert set(official) == GAMES
    assert sorted(scores, key=lambda row: row["game_id"]) == sorted(
        (episode["gateway_row"] for episode in circuit["episodes"]), key=lambda row: row["game_id"])
    games = {}
    for episode in circuit["episodes"]:
        game = episode["game"]
        assert episode == read(directory / "games" / game / "practice.json")
        assert episode["game_s"] == 30 and episode["notebook_sha256"] == trial
        assert episode["practice_date"] == date and episode["practice_seed_salt"] == salt
        turns = rows(directory / "games" / game / "turns.jsonl")
        checks = [row for row in witness if row["game"] == game]
        assert len(turns) == len(checks) == episode["steps"] == 149
        assert [turn["frame"] for turn in turns] == list(range(4, 600, 4))
        for check, turn in zip(checks, turns, strict=True):
            assert check["frame"] == turn["frame"] and check["image_sha256"] == turn["image_sha256"]
            assert check["driver"] == check["comparison"] == {"tool": turn["tool"], "params": turn["params"]}
        assert not any(episode[key] for key in ("dropped", "refused", "agent_errors"))
        for before, after in zip(turns, turns[1:]):
            ack = after["previous"]
            assert ack["ok"] and not ack["error"] and ack["tool"] == before["tool"]
        result = official[game]
        assert result["status"] == "ok" and result["steps"] == 149
        assert result["score"] == episode["raw_score"]
        assert result["normalized_score"] == episode["gateway_row"]["score"]
        score = episode["practice_score"]
        picture = score["picture"]
        if picture:
            original = directory / "games" / game / picture["image"]
            assert sha256(original.read_bytes()).hexdigest() == picture["sha256"]
            assert any(turn["image_sha256"] == picture["sha256"] and turn["frame"] == picture["frame"]
                       for turn in turns)
        games[game] = {"seed": episode["seed"], "moves": len(turns), "receipts": len(turns) - 1,
                       "score": score["value"], "unit": score["unit"], "evidence": score["evidence"],
                       "lower_bound": score["lower_bound"], "raw": episode["raw_score"],
                       "official": episode["gateway_row"]["score"]}
    assert set(games) == GAMES
    return games


def run(working, harness, kit, candidate, selected):
    trial, baseline = (read(path / "package.json")["notebook"] for path in (HERE, PARENT))
    if harness:
        if sha256(candidate.read_bytes()).hexdigest() != trial or sha256(selected.read_bytes()).hexdigest() != baseline:
            raise ValueError("Wrong set of participants")
        expected = "599018002efdc0c9cefba3a83499e164fe36d1ef9f8f8d5bcd13d9abbe031b27"
        if sha256(harness.read_bytes()).hexdigest() != expected:
            raise ValueError("Expected the verified public two-notebook practice recorder")
    outcomes = {}
    for label, date in DATES.items():
        dest = working / label
        salt = f"cave-purchase-{label}-v1"
        if harness and not dest.exists():
            cmd = [sys.executable, harness, candidate, dest, "--official", kit, "--game", "all",
                   "--minutes", ".5", "--practice-date", date, "--practice-seed-salt", salt,
                   "--hash-frames", "--compare-notebook", selected]
            with (working / (label + ".log")).open("x") as log:
                subprocess.run(cmd, cwd=harness.parent, stdout=log, stderr=subprocess.STDOUT, check=True)
        outcomes[label] = check_circuit(dest, date, salt, trial, baseline)
    return outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("working", type=Path)
    parser.add_argument("participants", metavar="PATH", nargs="*", type=Path,
                        help="To play, supply the recorder, organizer kit, trial and selected notebooks")
    args = parser.parse_args()
    if len(args.participants) not in (0, 4):
        parser.error("Supply either only the receipt directory or all four paths for live play")
    paths = [path.resolve() for path in args.participants] or [None] * 4
    print(json.dumps(run(args.working.resolve(), *paths), indent=2))
