"""Read the frozen gameplay archives using the original independent optical referees."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
from prepare import CONTROLS

sys.path.insert(0, str(HERE.parent))
from boards import blue, check_board, digits, timeline
from check_external import contents
from referee import referee


def measure(path, mode, role, labels, ids):
    files = contents(path)
    decode = lambda name: json.loads(files[name])
    protocol = json.loads((HERE.parent / "protocol.json").read_bytes())
    identity = ids["parent" if role == "baseline" else "candidate"]
    game = "court_b" if mode == "b" else "court_a"
    fixture = protocol["fixtures"][game]
    served = decode("served.json")
    practice = decode("practice.json")
    (result,) = decode("gga_run_details.json")["per_game_results"]
    assert served["notebook"] == practice["notebook_sha256"] == identity
    assert served["paddle"] == ids[("parent" if role == "baseline" else "candidate") + "_paddle"]
    assert served["agent"] == practice["source_sha256"]
    assert pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts() == [practice["gateway_row"]]
    assert result["status"] == "ok" and practice["game"] == result["game_id"] == game
    assert practice["practice_date"] == protocol["date"] and result["seed"] == practice["seed"]
    assert result["elapsed_s"] == practice["game_s"] == 30
    packets = decode("pictures.json")
    actions = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    assert result["steps"] == practice["steps"] == len(packets) == len(actions)
    info = packets[0]["info"]
    assert not {"game_id", "title", "genre"}.intersection(info)
    assert info["controls"] == (CONTROLS if mode == "mouse" else fixture["controls"])
    assert info["description"] == fixture["description"] and [info["width"],info["height"]] == protocol["viewport"]
    assert info["fps"] == 20 and info["grid_frames"] == 4
    cadence = result["cadence_stats"]
    assert not practice["agent_errors"] and not result["action_errors"]
    assert cadence["replies"] == len(actions)
    frames = [p["frame"] for p in packets]
    expected = set(range(4, 600, 4))
    assert frames == sorted(set(frames)) and set(frames) <= expected
    seen_pictures = []
    decisions = []
    for packet, action in zip(packets, actions, strict=True):
        tick = packet["frame"]
        assert tick == action["frame"] and packet["seconds"] == action["seconds"] == tick / 20
        strip = packet["recent"]
        assert [t for t,_ in strip] == [n / 20 for n in range(tick - 3, tick + 1)]
        assert strip[-1][1] == packet["image"] == action["image_sha256"]
        for _, key in strip:
            assert sha256(files["pictures/" + key + ".jpg"]).hexdigest() == key
        seen_pictures.extend(strip)
        decisions.append([tick, action["tool"], action["params"]])
        if mode == "mouse" and role == "trial":
            assert action["tool"] in {"skip", "move"}
            if action["tool"] == "move":
                assert set(action["params"]) == {"x", "y"}
                assert 0 <= action["params"]["x"] < info["width"] and 0 <= action["params"]["y"] < info["height"]
    optical = referee(packets, lambda k: files["pictures/" + k + ".jpg"], game)
    row = dict(notebook=identity, asset_sha256=fixture["sha256"], seed=practice["seed"],
               opening=packets[0]["recent"], turns=len(actions), pictures=optical["frames"],
               missing_turns=sorted(expected.difference(frames)), tools=dict(Counter(a[1] for a in decisions)),
               refused=cadence["refused"], dropped=cadence["dropped"], replaced=cadence["replaced"],
               returns=[r["time"] for r in optical["returns"]],
               passes=[r["time"] for r in optical["beyond_paddle"]] if mode == "b" else None)
    if game == "court_a":
        board = check_board(files, labels)
        row.update(lives_read=board["readable_lives"], lost=board["life_decreases"],
                   clears=[r["time"] for r in board["resets"] if r["cause"] == "last brick"],
                   ending_bricks=board["final_bricks"], ending_lives=board["final_lives"])
    return row, seen_pictures, decisions


def linux_digits():
    # Manually transcribed from the three complete counters shown in linux-lives.png.
    references = (
        (1, "baseline", 29.8, "b130b8ce1cb185b76c26f664dc9b3ee1217949b5ea0c3418c7af6a12e47d7bee"),
        (2, "baseline", 0.2, "65f9d6787566ae01812aa1687e5811d834bf3de8f26661b1cbf0ce9e38d7ba03"),
        (3, "trial", 29.8, "a1f815d51f1e780ce8d44c05f0de30d6cd02bddc45f7d5b6a00f10f57564c0e0"),
    )
    labels = {}
    for number, role, stamp, key in references:
        files = contents(HERE / "linux" / (role + "-mouse.tar.xz"))
        assert dict(timeline(files))[stamp] == key
        jpeg = files["pictures/" + key + ".jpg"]
        assert sha256(jpeg).hexdigest() == key
        labels[number] = blue(jpeg)[4:22, 460:473]
    return labels


def compare(folder, modes, identity=HERE / "identity.json", baseline=None, host="mac"):
    labels = linux_digits() if host == "linux" else digits()
    ids = json.loads(identity.read_bytes())
    report = {}
    for mode in modes:
        runs = [measure(directory / (role + "-" + mode + ".tar.xz"), mode, role, labels, ids)
                for role, directory in (("baseline", baseline or folder), ("trial", folder))]
        (old, old_images, old_moves), (new, new_images, new_moves) = runs
        report[mode] = dict(baseline=old, trial=new, same_seed=old["seed"] == new["seed"],
                            same_opening=old["opening"] == new["opening"], identical_images=old_images == new_images,
                            identical_moves=old_moves == new_moves)
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("modes", nargs="*")
    parser.add_argument("--identity", type=Path, default=HERE / "identity.json")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--host", choices=("mac", "linux"), default="mac")
    args = parser.parse_args()
    modes = args.modes or ("mouse", "a", "b")
    if not set(modes) <= {"mouse", "a", "b"}:
        parser.error("unknown court")
    print(json.dumps(compare(args.folder, modes, args.identity, args.baseline, args.host), indent=2))
