"""Reconstruct the first diagnosed collision from the four-minute scouting game."""

import json
from audit import HERE, board, contents, long_game


def diagnose():
    settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]["wide"]
    selected = json.loads((HERE.parent / "early-identity.json").read_bytes())
    archive = HERE / "scout-wide.tar.xz"
    summary = long_game(archive, settings, selected, 240)
    files = contents(archive)
    pictures = {
        round(t * 20): key
        for p in json.loads(files["pictures.json"])
        for t, key in p["recent"]
    }
    rows = {r["frame"]: r for r in map(json.loads, files["turns.jsonl"].splitlines())}
    replay = json.loads((HERE / "scout-choice.json").read_bytes())
    cue = replay["frame"]
    assert rows[cue]["image_sha256"] == replay["picture"] == pictures[cue]
    assert rows[cue]["tool"] == replay["previous"]["tool"] == "skip"
    assert replay["trial"]["params"] == {"key": "ArrowRight"}

    def state(tick):
        return board(files["pictures/" + pictures[tick] + ".jpg"], settings["viewport"])

    prior, old_food = state(cue - 4)
    body, food = state(cue)
    assert food is None and body - prior == {old_food}
    head = tuple(replay["head"])
    assert head == old_food and replay["measured_turn_delay_cells"] == [1] * 4
    after, _ = state(cue + 4)
    (committed,) = after - body
    dx, dy = committed[0] - head[0], committed[1] - head[1]
    forward = (committed[0] + dx, committed[1] + dy)
    sides = [
        (committed[0] + dy, committed[1] - dx),
        (committed[0] - dy, committed[1] + dx),
    ]
    assert forward in body and all(side not in body for side in sides)
    incident = [(tick / 20, len(state(tick)[0])) for tick in range(cue, cue + 13, 4)]
    assert incident[-1][1] == 1 and summary["collapses"][0]["frame"] == cue + 12
    return dict(
        turns=summary["turns"],
        missed=summary["missing_decisions"],
        confirmed_pickups=summary["pickups"],
        longest=summary["maximum_body"],
        collapse_seconds=[r["seconds"] for r in summary["collapses"]],
        matching_decisions=replay["same_decisions_before_change"],
        cue_seconds=cue / 20,
        head=head,
        food_at_cue=food,
        already_committed=committed,
        occupied_next=forward,
        open_turns=sides,
        visible_lengths=incident,
        control=rows[cue]["tool"],
        trial=replay["trial"],
    )


if __name__ == "__main__":
    print(json.dumps(diagnose(), indent=2))
