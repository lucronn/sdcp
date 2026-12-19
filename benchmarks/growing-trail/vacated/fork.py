"""Compare actual decisions from the space-only and vacated-square players at the studied fork."""

import json
from observed_openings import HERE, POCKETS, Pictures, contents
from measure_trail import count


def read_rows(files):
    return {
        row["frame"]: row for row in map(json.loads, files["turns.jsonl"].splitlines())
    }


def event_pair(layout):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    size = protocol["settings"][layout]["viewport"]
    before = contents(POCKETS / f"ten-{layout}.tar.xz")
    after = contents(HERE / f"trial-{layout}.tar.xz")
    sources = {"space_only": before, "vacated": after}
    old, new = read_rows(before), read_rows(after)
    assert json.loads(before["served.json"])["notebook"] == protocol["previous_trial"]
    assert (
        json.loads(after["served.json"])["notebook"]
        == json.loads((HERE / "identity.json").read_bytes())["candidate"]
    )
    identical = 0
    first = None
    for frame in range(4, protocol["seconds"] * 20, 4):
        a, b = old.get(frame), new.get(frame)
        if (
            a is None
            or b is None
            or any(a[k] != b[k] for k in ("image_sha256", "tool", "params"))
        ):
            first = frame
            break
        identical += 1
    report = dict(same_picture_and_move=identical, first_difference=first)
    previous = json.loads((HERE / f"prefix-{layout}.json").read_bytes())
    report["archive_replay_matches_live_prefix"] = (
        previous["same_decisions_before_change"] == identical
        and previous["frame"] == first
    )
    if first is not None:
        report["first"] = {
            role: {k: rows[first][k] for k in ("image_sha256", "tool", "params")}
            if first in rows
            else None
            for role, rows in (("space_only", old), ("vacated", new))
        }
        if report["archive_replay_matches_live_prefix"]:
            for role, label in (("space_only", "previous"), ("vacated", "trial")):
                result = report["first"][role]
                report["archive_replay_matches_live_prefix"] &= (
                    result is not None
                    and result["image_sha256"] == previous["picture"]
                    and all(result[k] == previous[label][k] for k in ("tool", "params"))
                )
    if layout != "fresh":
        return report
    cue = next(
        r
        for r in json.loads((HERE / "openings.json").read_bytes())[layout]
        if r["options"]["intended"]["includes_vacated"]
    )
    fork = cue["frame"]
    target = tuple(cue["food"])
    traced = {}
    for role, files in sources.items():
        pics = Pictures(files, size)
        moves = read_rows(files)
        all_events = count(
            pics.timeline, lambda key: files["pictures/" + key + ".jpg"], size
        )
        later = [e for e in all_events["events"] if e["frame"] > fork]
        restarts = [e for e in all_events["resets"] if e["frame"] > fork]
        pickup = later[0] if later else None
        reset = restarts[0]["frame"] if restarts else None
        got_target = bool(
            pickup
            and pickup["old_food"] == target
            and (reset is None or pickup["confirmed_frame"] < reset)
        )
        row = moves.get(fork)
        next_row = moves.get(fork + 4)
        traced[role] = dict(
            same_fork_picture=pics.timeline.get(fork) == cue["picture"],
            decision={k: row[k] for k in ("tool", "params")} if row else None,
            receipt=next_row["previous"] if next_row else None,
            got_original_food_before_restart=got_target,
            next_confirmed_pickup=pickup,
            next_restart_frame=reset,
        )
    report["original_fork"] = dict(frame=fork, target=target, players=traced)
    return report


if __name__ == "__main__":
    print(json.dumps({name: event_pair(name) for name in ("wide", "fresh")}, indent=2))
