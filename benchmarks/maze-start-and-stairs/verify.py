"""Recheck four organizer games, seven archived stair inputs and both notebook circuits."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
STAIRS = HERE.parent / "maze-stair-arrivals"
sys.path.insert(0, str(STAIRS))
from check import Pictures, examine, packed
from check_circuits import verify as verify_circuit


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def replayed(identity):
    replay = packed(HERE / "replay.json.gz")
    assert replay["source"] == identity["candidate_agent"]
    assert set(replay["months"]) == {"march", "june", "august"}
    results = {}
    for month, record in replay["months"].items():
        archive = STAIRS / (month + "-trial.json.gz")
        assert sha256(archive.read_bytes()).hexdigest() == record["archived_journal"]
        turns = packed(archive)["turns"]
        assert len(turns) == len(record["turns"]) == 599
        assert record["turns"][0]["recognized_title"]
        for new, old in zip(record["turns"], turns, strict=True):
            assert new["frame"] == old["frame"] and new["image"] == old["image_sha256"]
            assert new["action"] == [old["tool"], old["params"]]
        historical = lines(STAIRS / (month + "-stair.jsonl"))
        expected = [
            r["origin"]
            for r in historical
            if r["sent"] and r["frame"] == r["origin"] + 4
        ]
        observed = [
            r["issued_stair_from"] for r in record["turns"] if "issued_stair_from" in r
        ]
        assert observed == expected
        results[month] = dict(
            recognized_title=True, matched_actions=len(turns), stair_origins=observed
        )
    assert sum(len(r["stair_origins"]) for r in results.values()) == 7
    return results


def verify(sources=()):
    ids = json.loads((HERE / "identity.json").read_bytes())
    replay = replayed(ids)
    pics = Pictures(sources, destination=HERE / "pictures")
    games = {}
    for month, date in (("march", "2026-03-11"), ("september", "2026-09-06")):
        before, after = [
            packed(HERE / "games" / f"{month}-{case}.json.gz")
            for case in ("selected", "trial")
        ]
        trace = lines(HERE / "games" / (month + "-stair.jsonl"))
        comparison = examine(month, before, after, ids, trace, pics, practice_date=date)
        comparison.update(practice_date=date, seed=after["receipt"]["seed"])
        games[month] = comparison
    march = games["march"]
    sept = games["september"]
    matched = [
        (control["duration_frames"] - entry["arrival"]["duration_frames"]) / 20
        for entry in march["entrances"]
        if entry.get("arrival")
        for control in entry["controls"]
        if control["same_start_jpeg"]
    ]
    circuits = {
        host: verify_circuit(HERE / f"{host}-circuit.json.gz", ids)
        for host in ("mac", "linux")
    }
    suites = {}
    suite_runs = json.loads((HERE / "suites.json").read_bytes())
    for host in circuits:
        raw = (HERE / f"{host}-suite.log").read_bytes()
        suite = suite_runs[host]
        assert suite["exit"] == 0 and suite["source"] == ids["candidate_agent"]
        assert suite["log"] == sha256(raw).hexdigest()
        log = raw.decode()
        count = re.search(r"^Ran (\d+) tests? in .+s\s+OK\s*$", log, flags=re.M)
        assert count and int(count[1]) > 0
        suites[host] = int(count[1])
    optics = json.loads((HERE / "title-guards.json").read_bytes())
    assert len(optics["openings"]) == 3 and optics["unique_playable_jpegs"] == 1396
    assert optics["fallbacks"] == 5
    assert set(optics["independent_crop_removals"].values()) == {"rejected"}
    assert set(optics["encoded_negatives"].values()) == {"rejected"}
    stairs = json.loads((HERE / "stair-guards.json").read_bytes())
    assert all(
        item["ordinary_wait_and_arrival"]
        for cases in stairs["cases"].values()
        for item in cases
    )
    criteria = dict(
        march_higher_peak=march["trial"]["peak"] > march["selected"]["peak"],
        march_identical_start_gained_a_turn=any(t >= 0.2 for t in matched),
        all_issued_stairs_verified=all(
            r["issued"] == r["verified"] for r in games.values()
        ),
        september_peak_preserved=sept["trial"]["peak"] >= sept["selected"]["peak"],
        september_average_preserved=sept["trial"]["running_best_sum"]
        >= sept["selected"]["running_best_sum"],
        both_four_game_circuits_complete=all(c["clean"] for c in circuits.values()),
    )
    return dict(
        notebook=ids["candidate"],
        games=games,
        replay=replay,
        project_tests=suites,
        circuits=circuits,
        criteria=criteria,
        qualified=all(criteria.values()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--collect", nargs="*", type=Path, default=[])
    args = parser.parse_args()
    print(json.dumps(verify(args.collect), indent=2))
