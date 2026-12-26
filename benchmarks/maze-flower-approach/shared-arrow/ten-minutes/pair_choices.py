"""Find early arrows for which the other game actually showed the same intermediate picture."""

from bisect import bisect_right
from collections import Counter, defaultdict


def acknowledged(row, following):
    receipt = following["previous"]
    ran, received = receipt.get("run_frame"), receipt.get("received_frame")
    return (
        receipt.get("tool") == row["tool"]
        and receipt.get("ok") is True
        and not any(
            receipt.get(k) for k in ("dropped", "replaced", "error", "notice")
        )
        and type(ran) is int
        and type(received) is int
        and row["frame"]
        <= ran
        <= received
        <= receipt.get("frame", -1)
        == following["frame"]

    )


def abandoned_landings(rows, events):
    """Read the last pictured player, counters and terrain for each dropped follow-up."""
    trial = {row["frame"]: row for row in rows}
    static = str.maketrans("@f", "..")
    landings = []
    for event in events:
        if event.get("outcome") != "abandoned" or "middle_seen" not in event:
            continue
        start, middle, close = (
            trial[event[k]] for k in ("start", "middle_seen", "closed")
        )
        before, after = start["maze_tiles"], close.get("maze_tiles")
        if not after or not close.get("hud"):
            landings.append(
                {"start": start["frame"], "closed": close["frame"], "readable": False}
            )
            continue
        hud = start["hud"]
        harvest = event["flower_at_destination"]
        expected = {
            "player": event["middle"] if harvest else event["end"],
            "floor": hud["floor"],
            "nutrients": hud["nutrients"] + int(harvest),
            "battery": min(49, hud["battery"] + 9) if harvest else hud["battery"] - 2,
        }
        actual = {k: close["hud"][k] for k in ("floor", "nutrients", "battery")}
        actual["player"] = after.index("@")
        changes = [
            {"tile": i, "before": a, "after": b}
            for i, (a, b) in enumerate(zip(before, after, strict=True))
            if a.translate(static) != b.translate(static)
        ]
        landings.append(
            {
                "start": start["frame"],
                "middle_seen": middle["frame"],
                "closed": close["frame"],
                "readable": True,
                "landing": "harvest" if harvest else "walk",
                "expected": expected,
                "pictured": actual,
                "landing_matches": expected == actual,
                "changed_terrain": changes,
                "score": close["hud"]["score"],
                "pictures": [r["image_sha256"] for r in (start, middle, close)],
            }
        )
    return landings


def choices(rows, events, starts):
    origins = defaultdict(list)
    parent = {row["frame"]: row for row in rows["parent"]}
    trial = {row["frame"]: row for row in rows["trial"]}
    for row in rows["parent"]:
        if row["key"]:
            attempt = bisect_right(starts["parent"], row["frame"])
            origins[attempt, row["image_sha256"], row["key"]].append(row["frame"])
    compared = []
    for event in events:
        if "sent" not in event or "middle_seen" not in event:
            continue
        start = trial[event["start"]]
        middle = trial[event["middle_seen"]]
        attempt = bisect_right(starts["trial"], event["start"])
        matches = []
        for frame in origins[attempt, start["image_sha256"], event["first"]]:
            wait, decision = parent.get(frame + 4), parent.get(frame + 8)
            if not (
                wait
                and decision
                and wait["tool"] == "skip"
                and acknowledged(parent[frame], wait)
                and acknowledged(wait, decision)
                and decision["key"]
                and wait["image_sha256"] == trial[event["sent"]]["image_sha256"]
                and decision["image_sha256"] == middle["image_sha256"]
            ):
                continue
            matches.append((frame, decision))
        item = {
            "attempt": attempt,
            "trial_start": event["start"],
            "trial_key": event["second"],
        }
        if len(matches) != 1:
            item["comparison"] = (
                "ambiguous" if matches else "no matching pictures and wait"
            )
        else:
            frame, decision = matches[0]
            item.update(
                parent_start=frame,
                parent_decision=decision["frame"],
                parent_key=decision["key"],
                middle_picture=middle["image_sha256"],
            )
            if decision["key"] != event["second"]:
                item["comparison"] = "different next key"
            else:
                item["comparison"] = "same next key"
                end = parent.get(frame + 16)
                trial_end = trial.get(event.get("closed"))
                if end and trial_end and event.get("outcome") in ("walk", "harvest"):
                    item["identical_landing_picture"] = (
                        end["image_sha256"] == trial_end["image_sha256"]
                    )
        compared.append(item)
    return {
        "counts": dict(Counter(item["comparison"] for item in compared)),
        "comparisons": compared,
    }
