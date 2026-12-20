"""Verify the four-game delivery and the separate one-minute Linux control."""

import json

from records import HERE, circuit, contents, following_gap, read, reply_intervals


def check():
    result = read(HERE / "results.json")
    roster = result["hosts"]["linux"]["circuit"]
    four = {g: row["turns"][1] for g, row in roster["games"].items()}
    assert list(four.values()) == [149] * 4
    path = HERE / "march-cave-minute.tar.xz"
    card, rows = circuit(
        path, result["candidate"], {"cavebots"}, 60, practice_date="2026-03-11"
    )
    assert card["served"]["agent"] == read(HERE / "linux-build.json")["candidate_agent"]
    game = card["games"]["cavebots"]
    files = contents(path)
    ticks = list(map(json.loads, files["decision-timings.jsonl"].splitlines()))
    events = list(map(json.loads, files["notebook/agent-timings.jsonl"].splitlines()))
    turns = list(rows["cavebots"].values())
    session = events[0]["agent_clock"]["session"]
    gaps = []
    for i, (turn, event, tick) in enumerate(zip(turns, events, ticks, strict=True)):
        assert turn["frame"] == event["frame"] == tick["frame"]
        assert turn["seconds"] == tick["seconds"] == event["seconds"]
        assert (
            reply_intervals(turn, event, session) == tick["intervals"]
            and tick["ok"] == event["ok"]
        )
        gap = following_gap(turn, turns[i + 1]) if i + 1 < len(turns) else None
        assert gap == tick.get("following_gap")
        if gap:
            gaps.append(
                {
                    "after": turn["frame"],
                    "first": gap["first"],
                    "last": gap["last"],
                    "gateway_ms": turn["relay_ms"],
                    "callback_ms": tick["agent_wall_ns"] / 1e6,
                }
            )
    errors = {k: game[k] for k in ("errors", "refused", "dropped")}
    missing = sorted(set(range(4, 1200, 4)) - set(rows["cavebots"]))
    assert len(turns) == game["turns"] and len(missing) == game["missed"]
    return {
        "candidate": result["candidate"],
        "ordinary": four,
        "minute": {
            "practice_date": "2026-03-11",
            "turns": game["turns"],
            "scheduled": 299,
            "missing": missing,
            "bounded_gaps": gaps,
            "control_errors": errors,
            "outcome": game["outcome"],
        },
        "delivered": sum(four.values()) + game["turns"],
        "scheduled": 895,
        "delivery_target_met": (not missing and not any(errors.values())),
    }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
