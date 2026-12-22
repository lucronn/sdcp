"""Reconstruct each visible purchase and excavation from the original camera and input records."""

import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "cases.json").read_bytes())
PINS = json.loads((HERE / "identity.json").read_bytes())


def read(path):
    return json.loads(path.read_bytes())


def assess(
    folder,
    pictures,
    case,
    role,
    *,
    game_seconds=30,
    day="2026-07-23",
    salt=None,
    observe_scene=None,
):
    book = PINS["prior" if role == "release" else "trial"]
    def check_brief(info):
        assert not {"game_id", "title", "genre"}.intersection(info)
        assert all(info[k] == v for k, v in CASES[case].items())

    expected_salt = salt if salt is not None else ("cave-second-shift" if case == "B" else None)
    return assess_recording(folder, pictures, book, game_seconds, day, expected_salt, check_brief, observe_scene)


def assess_recording(folder, pictures, book, game_seconds, day, salt, check_brief, observe_scene=None):
    from cave_excavation import DigReadback
    from cave_practice import BattleIntervals, BuildReadback

    episode = read(folder / "practice.json")
    (game,) = read(folder / "gga_run_details.json")["per_game_results"]
    (saved,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert (
        episode["notebook_sha256"] == book
        and episode["game"] == game["game_id"] == saved["game_id"] == "cavebots"
    )
    assert episode["minutes"] * 60 == game_seconds
    assert (
        episode["practice_date"] == day
        and episode.get("practice_seed_salt") == salt
    )
    assert (
        episode["seed"] == game["seed"]
        and saved == episode["gateway_row"]
        and saved["score"] == game["normalized_score"]
    )
    packets = read(folder / "pictures.json")
    rows = [json.loads(s) for s in (folder / "turns.jsonl").read_bytes().splitlines()]
    info = packets[0]["info"]
    check_brief(info)
    assert (info["width"], info["height"], info["fps"]) == (1600, 900, 20)
    clean = (
        [row["frame"] for row in rows] == list(range(4, game_seconds * 20, 4))
        and len(rows) == episode["steps"] == game["cadence_stats"]["replies"]
        and episode["game_s"] == game_seconds
        and episode["wall_capped_s"] is None
        and game["status"] == "ok"
        and not game["action_errors"]
        and not any(episode[k] for k in ("dropped", "refused", "agent_errors"))
        and not any(
            game["cadence_stats"][k]
            for k in ("dropped", "refused", "replaced", "reloads", "relaunches")
        )
    )
    builds, digs, survival = BuildReadback(), DigReadback(), BattleIntervals()
    purchases = []
    digs_at = []
    seen = set()
    scenes = Counter()
    previous = None
    for row, record in zip(rows, packets, strict=True):
        tick = row["frame"]
        assert row["fps"] == 20 and row["grid_frames"] == 4
        assert (tick, row["seconds"], row["image_sha256"]) == (
            record["frame"],
            record["seconds"],
            record["image"],
        )
        frames = []
        for index, (seconds, key) in enumerate(record["recent"]):
            assert seconds == (tick - 3 + index) / 20
            data = (pictures / (key + ".jpg")).read_bytes()
            if key not in seen:
                assert sha256(data).hexdigest() == key
                seen.add(key)
            frames.append((seconds, data))
        assert len(frames) == 4 and record["recent"][-1] == [tick / 20, record["image"]]
        if previous:
            ack = row["previous"]
            clean = clean and (
                ack.get("ok") is True
                and ack.get("tool") == previous["tool"]
                and ack.get("frame") == tick
                and previous["frame"]
                < ack["run_frame"]
                <= ack["received_frame"]
                <= tick
                and not any(
                    ack.get(k)
                    for k in ("error", "notice", "replaced", "dropped", "refused")
                )
            )
        previous = row
        packet = {
            "frame": tick,
            "elapsed_s": tick / 20,
            "held": record["held"],
            "last_action": row["previous"],
            "frames": frames,
            "image": frames[-1][1],
            "info": info,
            "fps": 20,
            "grid_frames": 4,
        }
        reply = {"tool": row["tool"], "params": row["params"]}
        scene, events = builds.read_picture(packet, reply)
        if observe_scene is not None:
            observe_scene(packet, row, scene)
        # The organizer serializes screen coordinates as JSON arrays.
        for event in events.values():
            event["point"] = list(event["point"])
        assert scene == row["cave_scene"]
        scenes[scene] += 1
        for name in ("cave_build_spend", "cave_build_offer"):
            logged = row.get(name)
            assert (logged is None) == (name not in events)
            if logged is not None:
                assert {k: v for k, v in logged.items() if k != "image"} == events[name]
        if "cave_build_spend" in events:
            purchases.append(events["cave_build_spend"])
        totals_before = digs.summary()["excavated"]
        digs.observe(packet, reply, scene)
        if digs.summary()["excavated"] > totals_before:
            digs_at.append(tick)
        survival.observe(
            {"t": tick / 20, "frame": tick, "grid_frames": 4, "scene": scene}
        )
    assert episode["cave_digs"] == digs.summary()
    assert [
        {k: v for k, v in item.items() if k != "image"}
        for item in episode["cave_builds"]["verified"]
    ] == purchases
    duration = survival.best_seconds() if survival.best else None
    assert (duration or 0) == (
        episode["cave_survival"]["best_battle_hud_interval"] or {}
    ).get("duration_s", 0)
    assert all(
        spend["stone"] - spend["stone_after"] == spend["cost"] for spend in purchases
    )
    return {
        "notebook": book,
        "seed": game["seed"],
        "clean": bool(clean),
        "turns": len(rows),
        "camera_frames": 4 * len(rows),
        "distinct_jpegs": len(seen),
        "scene_counts": dict(scenes),
        "survival_s": duration,
        "excavations": len(digs_at),
        "dig_frames": digs_at,
        "generators": sum(v["recipe"] == "power" for v in purchases),
        "purchases": purchases,
        "raw_score": game["score"],
        "saved_score": saved["score"],
    }


def compare(root):
    recorded = {}
    for pair, case, prefix in [
        ("Mac A", "A", ""),
        ("Mac B", "B", ""),
        ("Linux B", "B", "linux-"),
    ]:
        arms = {
            role: assess(
                root / (prefix + case + "-" + role), root / "pictures", case, role
            )
            for role in ("release", "trial")
        }
        prior, new = arms["release"], arms["trial"]
        assert prior["seed"] == new["seed"]
        recorded[pair] = {
            **arms,
            "qualified": prior["clean"]
            and new["clean"]
            and new["generators"] >= prior["generators"] + 1,
        }

    def route(folder):
        frames = [
            shot for row in read(folder / "pictures.json") for shot in row["recent"]
        ]
        turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
        controls = [(row["frame"], row["tool"], row["params"]) for row in turns]
        return frames, controls

    counts = {}
    for role in ("release", "trial"):
        first_frames, first_moves = route(root / ("A-" + role))
        next_frames, next_moves = route(root / ("B-" + role))
        counts[role] = {
            "frames": sum(
                a == b for a, b in zip(first_frames, next_frames, strict=True)
            ),
            "controls": sum(
                a == b for a, b in zip(first_moves, next_moves, strict=True)
            ),
        }
    recorded["Mac B"]["matches_to_first_wording"] = counts
    return recorded


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("source", type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    sys.path.insert(0, str(a.source.resolve()))
    result = compare(a.originals)
    file = HERE / "results.json"
    if a.write:
        file.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert read(file) == result
    for name, arm in result.items():
        print(
            name,
            [
                (r, arm[r]["generators"], arm[r]["excavations"], arm[r]["survival_s"])
                for r in ("release", "trial")
            ],
            arm["qualified"],
        )
