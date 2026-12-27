"""Recount a three-minute field_turns recording from its organizer log and pictures."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zlib import crc32

import polars as pl

PLACEMENT = Path(__file__).resolve().parents[1] / "placement"
sys.path.insert(0, str(PLACEMENT))
from check_games import contents, pictured_outcomes
from measure import count_pile


# The two programs from placement/double-descent/measure_drops.py differ by
# one release frame when Down was already held at the start of a pair.
DOUBLE = [
    {"keys": ["ArrowDown"], "duration_frames": 1},
    {"keys": [], "duration_frames": 1},
    {"keys": ["ArrowDown"], "duration_frames": 1},
    {"keys": [], "duration_frames": 0},
]
ALLOWED = [
    ("skip", {}),
    *(("press_key", {"key": key}) for key in ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")),
    ("sequence", {"steps": DOUBLE}),
    ("sequence", {"steps": [{"keys": [], "duration_frames": 1}, *DOUBLE]}),
]


def acknowledged(previous, current):
    receipt = current["previous"] or {}
    ran, received = receipt.get("run_frame"), receipt.get("received_frame")
    return (
        receipt.get("ok") is True
        and receipt.get("tool") == previous["tool"]
        and receipt.get("frame") == current["frame"] == previous["frame"] + 4
        and type(ran) is int and type(received) is int
        and previous["frame"] < ran <= received <= current["frame"]
        and not any(receipt.get(k) for k in ("dropped", "error", "notice", "refused", "replaced"))
    )


def score(archive: Path, notebook: str, salt: str) -> dict:
    """Reject inconsistent evidence and keep incomplete games visible as failed deliveries."""
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    protocol = json.loads((PLACEMENT / "last-column/protocol.json").read_bytes())
    game, size = protocol["game"], protocol["info"]["viewport"]
    files = contents(archive)
    served = json.loads(files["served.json"])
    run = json.loads(files["practice.json"])
    official, = json.loads(files["gga_run_details.json"])["per_game_results"]
    packets = json.loads(files["pictures.json"])
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]

    assert run["notebook_sha256"] == served["notebook"] == notebook
    assert run["source_sha256"] == served["agent"]
    assert run["game"] == official["game_id"] == game == "field_turns"
    assert run["practice_date"] == protocol["day"] and run["minutes"] == 3
    assert run.get("practice_seed_salt") == salt and run["seed"] == official["seed"]
    if salt is not None:
        assert run["seed"] == crc32(f"{salt}:{game}".encode())
    assert run["raw_score"] is official["score"] is None
    assert run["gateway_row"] == {"game_id": game, "score": 0.0}
    assert pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts() == [run["gateway_row"]]
    info = packets[0]["info"]
    assert not {"title", "genre", "game_id"}.intersection(info)
    assert [info["width"], info["height"]] == size
    assert all(info[k] == protocol["info"][k] for k in ("controls", "description"))
    assert (info["fps"], info["grid_frames"]) == (20, 4)

    timeline = {}
    assert not turns[0]["previous"]
    for packet, turn in zip(packets, turns, strict=True):
        frame = packet["frame"]
        assert frame == turn["frame"] and (turn["fps"], turn["grid_frames"]) == (20, 4)
        assert packet["seconds"] == turn["seconds"] == frame / 20
        assert packet["image"] == turn["image_sha256"] == packet["recent"][-1][1]
        assert turn["image_bytes"] == len(files[f"pictures/{packet['image']}.jpg"])
        assert turn["key"] == turn["params"].get("key")
        assert (turn["tool"], turn["params"]) in ALLOWED, frame
        for tick, (seconds, key) in zip(range(frame - 3, frame + 1), packet["recent"], strict=True):
            assert seconds == tick / 20 and tick not in timeline
            timeline[tick] = key
    assert run["frame_hashes"] == dict(frames=len(turns), jpeg_bytes=sum(t["image_bytes"] for t in turns))
    assert {name for name in files if name.startswith("pictures/")} == {
        f"pictures/{key}.jpg" for key in timeline.values()
    }

    # count_pile checks each distinct JPEG digest and reads the first loss banner.
    pile = count_pile(timeline, lambda key: files[f"pictures/{key}.jpg"], size)
    terminal = pile["terminal"]
    witnesses, ending = pictured_outcomes(files, size, pile["clears"], terminal)
    rows = sum(len(event["rows"]) for event in witnesses if event["verified"])
    unresolved = [event["frame"] for event in witnesses if not event["verified"]]

    # Only the first 898 actions can have an individual receipt in the next picture.
    frames = [turn["frame"] for turn in turns]
    schedule = list(range(4, 3600, 4))
    invalid = [a["frame"] for a, b in zip(turns, turns[1:]) if not acknowledged(a, b)]
    cadence, render = official["cadence_stats"], official["render_stats"]
    actions = Counter(turn["tool"] for turn in turns)
    checks = dict(
        clock=(
            official["status"] == "ok"
            and official["elapsed_s"] == run["game_s"] == render["game_s"] == 180
            and run["wall_capped_s"] is render["wall_capped_s"] is None
        ),
        drawn=official["picture_stats"]["drawn"] == 3600,
        schedule=frames == schedule,
        replies=(
            len(turns) == run["steps"] == official["steps"] == cadence["replies"] == 899
            and actions["skip"] == cadence["skipped"]
        ),
        receipts=not invalid and len(turns) - 1 == 898,
        agent=run["agent_errors"] == 0 and not any(t.get("agent_error") for t in turns),
        inputs=(
            run["refused"] == official["action_errors"] == run["dropped"] == official["dropped"] == 0
            and render["input_timeouts"] == 0
        ),
        cadence=all(cadence[k] == 0 for k in ("refused", "dropped", "replaced", "relaunches", "reloads")),
    )
    failures = [name for name, passed in checks.items() if not passed]
    delivery = not failures
    if unresolved or rows != pile["pictured_row_clears"]:
        failures.append("unverified_clears")
    return dict(
        archive_sha256=sha256(archive.read_bytes()).hexdigest(), notebook=notebook,
        source=served["agent"], falling_blocks=served["falling_blocks"], seed=run["seed"], salt=salt,
        opening=packets[0]["recent"], replies=len(turns), receipts=len(turns) - 1 - len(invalid),
        missing_frames=sorted(set(schedule) - set(frames)), invalid_receipts=invalid,
        actions=dict(actions), pictures=len(timeline), distinct_pictures=len(set(timeline.values())),
        delivery=delivery, failures=failures, raw_score=run["raw_score"], gateway_row=run["gateway_row"],
        rows=rows, pictured_rows=pile["pictured_row_clears"], clears=witnesses, unresolved_clears=unresolved,
        terminal=terminal["frame"] if terminal else None,
        terminal_picture=terminal["picture"] if terminal else None, ending_pile=ending,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("notebook", help="Expected notebook SHA-256")
    parser.add_argument("salt", nargs="?", help="Expected practice seed salt")
    result = score(**vars(parser.parse_args()))
    print(json.dumps(result, indent=2, allow_nan=False))
    sys.exit(1 if result["failures"] else 0)
