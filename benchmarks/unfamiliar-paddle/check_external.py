"""Compare the served notebooks using their original JPEGs and the organizer's replies."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import subprocess
import tarfile
from tempfile import TemporaryDirectory

import polars as pl

from referee import referee

HERE = Path(__file__).resolve().parent


def contents(path):
    with tarfile.open(path, "r|xz") as archive:
        return {member.name: archive.extractfile(member).read() for member in archive}


def check_game(name, protocol, identity, folder=HERE / "games", minutes=None):
    role, axis = name.split("-")
    game = "court_" + axis
    files = contents(folder / (name + ".tar.xz"))
    primary = minutes is None
    if primary:
        minutes = protocol["minutes"]
    last_tick = int(minutes * 60 * 20)
    scheduled = set(range(4, last_tick, 4))

    def read(key):
        return json.loads(files[key])

    served = read("served.json")
    practice = read("practice.json")
    (result,) = read("gga_run_details.json")["per_game_results"]
    assert served["agent"] == practice["source_sha256"]
    assert served["notebook"] == practice["notebook_sha256"] == identity
    if role != "baseline":
        ids = json.loads(
            (
                HERE / ("short-identity.json" if role == "short" else "identity.json")
            ).read_bytes()
        )
        assert (served["agent"], served["paddle"]) == (ids["agent"], ids["module"])
    else:
        assert served["paddle"] is None
    assert practice["game"] == result["game_id"] == game and result["status"] == "ok"
    assert (
        practice["minutes"] == minutes and practice["practice_date"] == protocol["date"]
    )
    assert (
        result["elapsed_s"] == practice["game_s"] == minutes * 60
        and practice["seed"] == result["seed"]
    )
    assert result["score"] == practice["raw_score"] is None
    assert pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts() == [
        practice["gateway_row"]
    ]
    history = read("pictures.json")
    actions = [json.loads(row) for row in files["turns.jsonl"].splitlines()]
    assert result["steps"] == practice["steps"] == len(actions) == len(history)
    ticks = [packet["frame"] for packet in history]
    assert ticks == sorted(set(ticks)) and set(ticks) <= scheduled
    if primary:
        assert set(ticks) == scheduled
    assert practice["agent_errors"] == result["action_errors"] == 0
    cadence = result["cadence_stats"]
    assert (
        cadence["replies"] == len(actions)
        and cadence["refused"] == cadence["dropped"] == 0
    )
    assert (
        sum(bool(row["previous"].get("replaced")) for row in actions)
        == cadence["replaced"]
    )
    info = history[0]["info"]
    assert not {"title", "game_id", "genre"}.intersection(info)
    fixture = protocol["fixtures"][game]
    assert (
        info["controls"] == fixture["controls"]
        and info["description"] == fixture["description"]
    )
    assert [info["width"], info["height"]] == protocol["viewport"]
    assert info["fps"] == 20 and info["grid_frames"] == 4
    keys = {"ArrowLeft", "ArrowRight"} if axis == "a" else {"ArrowUp", "ArrowDown"}
    for i, (packet, action) in enumerate(zip(history, actions, strict=True), 1):
        tick = action["frame"]
        assert packet["frame"] == tick
        assert packet["seconds"] == action["seconds"] == tick / 20
        strip = packet["recent"]
        assert [r[0] for r in strip] == [f / 20 for f in range(tick - 3, tick + 1)]
        assert strip[-1][1] == packet["image"] == action["image_sha256"]
        assert (
            len(files["pictures/" + packet["image"] + ".jpg"]) == action["image_bytes"]
        )
        assert i == 1 or (
            action["previous"]["ok"] and not action["previous"].get("dropped")
        )
        if role != "baseline":
            assert action["tool"] in {"hold_keys", "wait", "skip"}
            if action["tool"] == "hold_keys":
                (key,) = action["params"]["keys"]
                assert key in keys and 0 < action["params"]["duration_ms"] <= (
                    150 if role == "short" else 200
                )
            if action["tool"] == "wait":
                assert action["params"]["release_inputs"] is True
    optical = referee(history, lambda key: files["pictures/" + key + ".jpg"], game)
    assert optical["frames"] == 4 * len(history)
    result = dict(
        served=served,
        seed=result["seed"],
        opening=history[0]["recent"],
        decisions=len(actions),
        actions=dict(sorted(Counter(a["tool"] for a in actions).items())),
        replaced=cadence["replaced"],
        refused=cadence["refused"],
        dropped=cadence["dropped"],
        returns=optical["returns"],
        beyond_paddle=optical["beyond_paddle"] if axis == "b" else None,
        bricks=optical["best_bricks"],
        game_pictures=optical["frames"],
        different_pictures=optical["distinct_pictures"],
    )
    if not primary:
        result["beyond_far_paddle"] = optical["beyond_far_paddle"]
        timings = sorted(row["relay_ms"] for row in actions)
        result["gateway_round_trip_ms"] = {
            "median": median(timings),
            "p95": timings[(95 * len(timings) + 99) // 100 - 1],
            "max": timings[-1],
        }
    return result


def check():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    receipts = json.loads((HERE / "fixture-receipts.json").read_bytes())
    assert (
        receipts["preflight"]["delivered_picture_packets"] == 0
        and not receipts["preflight"]["organizer_result_exists"]
    )
    for game, fixture in protocol["fixtures"].items():
        entry = receipts["registry"]["games"][game]
        assert entry["published"] is False and entry["controls"] == fixture["controls"]
        assert receipts["game_files"][game] == fixture["sha256"]
    books = dict(baseline=protocol["parent"])
    for role, filename in (
        ("trial", "identity.json"),
        ("short", "short-identity.json"),
    ):
        ids = json.loads((HERE / filename).read_bytes())
        assert ids["parent"] == books["baseline"]
        books[role] = ids["candidate"]
        with TemporaryDirectory() as tmp:
            module = Path(tmp) / "paddle.py"
            module.write_bytes((HERE / "paddle.py").read_bytes())
            if role == "short":
                subprocess.run(
                    ["patch", "-s", "-p1", "-i", str(HERE / "short-pulses.patch")],
                    cwd=tmp,
                    check=True,
                )
            assert sha256(module.read_bytes()).hexdigest() == ids["module"]
    outcomes = {}
    for axis in ("a", "b"):
        runs = {
            role: check_game(role + "-" + axis, protocol, digest)
            for role, digest in books.items()
        }
        for trial in runs.values():
            assert (
                trial["opening"] == runs["baseline"]["opening"]
                and trial["seed"] == runs["baseline"]["seed"]
            )
        outcomes[protocol["fixtures"]["court_" + axis]["source"]] = runs
    return outcomes


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
