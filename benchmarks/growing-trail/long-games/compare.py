"""Find the first different move on the same picture and check the following game frames."""

import argparse
import json
from audit import HERE, board, contents


def study(layout, directory=HERE):
    protocol = json.loads((directory / "protocol.json").read_bytes())
    shape = protocol["settings"][layout]["viewport"]
    sources = {
        role: contents(directory / f"{role}-{layout}.tar.xz")
        for role in ("control", "trial")
    }
    replies = {
        role: {
            row["frame"]: row
            for row in map(json.loads, source["turns.jsonl"].splitlines())
        }
        for role, source in sources.items()
    }
    ticks = {
        role: {
            round(t * 20): k
            for p in json.loads(source["pictures.json"])
            for t, k in p["recent"]
        }
        for role, source in sources.items()
    }
    keys = sorted(set(replies["control"]) & set(replies["trial"]))
    common_ticks = sorted(ticks["control"].keys() & ticks["trial"].keys())
    earliest_image_difference = next(
        (k for k in common_ticks if ticks["control"][k] != ticks["trial"][k]), None
    )
    earliest_move_difference = None
    for frame in keys:
        a, b = (replies[role][frame] for role in ("control", "trial"))
        if (a["tool"], a["params"]) != (
            b["tool"],
            b["params"],
        ) and earliest_move_difference is None:
            earliest_move_difference = frame
    boundaries = [
        n
        for n in (earliest_image_difference, earliest_move_difference)
        if n is not None
    ]
    same = sum(k < min(boundaries) for k in keys) if boundaries else len(keys)
    if earliest_move_difference is None:
        return dict(
            common_decisions=len(keys),
            identical_prefix=same,
            first_move_difference=None,
            first_image_difference=earliest_image_difference,
        )
    frame = earliest_move_difference
    replay = json.loads((directory / f"prefix-{layout}.json").read_bytes())
    assert replay["prior"] == len(replies["control"])
    assert replay["same_decisions_before_change"] == same
    assert (
        replay["frame"] == frame
        and replay["picture"] == ticks["trial"][frame] == ticks["control"][frame]
    )
    for role, recorded in (("control", "previous"), ("trial", "trial")):
        reply = replies[role][frame]
        assert replay[recorded] == {"tool": reply["tool"], "params": reply["params"]}
    out = {}
    for role in ("control", "trial"):
        rows = replies[role]
        decision = rows[frame]
        next_row = rows.get(frame + 4)
        pictures = []
        for k in range(frame - 4, frame + 25, 4):
            key = ticks[role].get(k)
            if key is None:
                pictures.append(dict(frame=k, missing=True))
                continue
            source = sources[role]
            cells, food = board(source["pictures/" + key + ".jpg"], shape)
            before = ticks[role].get(k - 4)
            new = set()
            if before is not None:
                old, _ = board(source["pictures/" + before + ".jpg"], shape)
                new = cells - old
            pictures.append(
                dict(
                    frame=k,
                    time=k / 20,
                    picture=key,
                    visible_length=len(cells),
                    food=food,
                    new_head=list(next(iter(new))) if len(new) == 1 else None,
                )
            )
        out[role] = dict(
            tool=decision["tool"],
            params=decision["params"],
            receipt=next_row["previous"] if next_row is not None else None,
            pictures=pictures,
        )
    return dict(
        common_decisions=len(keys),
        identical_prefix=same,
        first_move_difference=frame,
        first_image_difference=earliest_image_difference,
        first_missing={
            role: next((k for k in range(4, frame + 1, 4) if k not in rows), None)
            for role, rows in replies.items()
        },
        same_picture_for_first_change=replies["control"][frame]["image_sha256"]
        == replies["trial"][frame]["image_sha256"],
        first_changed_move=out,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", choices=("wide", "fresh"))
    args = parser.parse_args()
    print(
        json.dumps(
            {
                k: study(k)
                for k in ([args.layout] if args.layout else ("wide", "fresh"))
            },
            indent=2,
        )
    )
