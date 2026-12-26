"""Evaluate the published pixel and speed criteria and compare the two real game clocks."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROLES = ("previous", "trial")


def load(path):
    return json.loads(path.read_bytes())


def evaluate(root, host):
    archived = {}
    pins = {
        role: load(
            (
                HERE
                if role == "trial"
                else HERE.parents[1] / "worded-game-starts/direction-bindings/sentences"
            )
            / "package.json"
        )
        for role in ROLES
    }
    for name, turns in (("opening", 149), ("crowded-a", 448), ("crowded-b", 449)):
        r = load(root / name / "result.json")
        previous, trial = (r["checked"][role] for role in ROLES)
        assert all(
            (r["checked"][role]["agent"], r["checked"][role]["notebook"])
            == (pins[role]["agent"], pins[role]["notebook"])
            for role in ROLES
        )
        assert (
            previous["turns"] == trial["turns"] == turns
            and previous["response_digest"] == trial["response_digest"]
        )
        before, after = previous["audit"], trial["audit"]
        assert (
            after["board_reads"] == before["board_reads"]
            and after["unknown"] == before["unknown"]
        )
        assert (
            before["recognitions"]
            == after["recognitions"] + after["hits"]
            == after["crop_requests"]
        )
        assert after["peak_pixel_bytes"] <= 1024 * 1024 and len(r["timing_pairs"]) == 6
        archived[name] = {
            "turns": turns,
            "matching_original_live": previous["matches_live"],
            "identical_board_reads": after["board_reads"],
            "unknown_face_readings": after["unknown"],
            "old_reads": before["recognitions"],
            "new_reads": after["recognitions"],
            "percent_fewer_reads": round(
                100 * after["hits"] / before["recognitions"], 2
            ),
            "peak_bytes": after["peak_pixel_bytes"],
            "percent_less_cpu": r["percent_less_cpu"],
            "medians": r["medians"],
        }
    live = {}
    for seed in ("1", "2"):
        pair = {}
        for role in ROLES:
            folder = root / f"seed-{seed}-{role}"
            r = load(folder / "result.json")
            t = load(folder / "timeline.json")
            assert (
                r["notebook"] == pins[role]["notebook"]
                and r["replies"] == len(t)
                and t[0]["picture"] == r["opening"]
            )
            assert r["seconds"] == 30 and r["missing"] == sorted(
                set(range(4, 600, 4)) - {row["frame"] for row in t}
            )
            assert (
                r["replies"] + len(r["missing"]) == 149
                and sum(r["tools"].values()) == r["replies"]
            )
            grouped = r["moves"]["move_outcomes"]
            assert sum(grouped.values()) == sum(r["keys"].values())
            pair[role] = dict(
                seed=r["seed"],
                opening=r["opening"],
                replies=r["replies"],
                missing=r["missing"],
                errors=r["errors"],
                keypresses=sum(r["keys"].values()),
                verified=grouped.get("verified", 0),
                outcomes=grouped,
                score=r["highest_agreeing_counters"],
                gateway=r["gateway_row"]["score"],
            )
        assert (
            pair["previous"]["opening"] == pair["trial"]["opening"]
            and pair["previous"]["seed"] == pair["trial"]["seed"]
        )
        live[seed] = pair
    assert live["1"]["trial"]["seed"] != live["2"]["trial"]["seed"]
    checks = {
        "all_three_saved_half_the_digit_reads": all(
            r["percent_fewer_reads"] >= 50 for r in archived.values()
        ),
        "two_cameras_saved_five_percent_player_cpu": sum(
            r["percent_less_cpu"] >= 5 for r in archived.values()
        )
        >= 2,
        "no_camera_regressed_more_than_three_percent_cpu": all(
            r["percent_less_cpu"] >= -3 for r in archived.values()
        ),
    }
    return {
        "host": host,
        "archived": archived,
        "fresh": live,
        "criteria": checks,
        "meets_thresholds": all(checks.values()),
    }


if __name__ == "__main__":
    root, host, out = sys.argv[1:]
    data = evaluate(Path(root), host)
    Path(out).write_text(json.dumps(data, indent=2) + "\n")
    print(data["criteria"])
