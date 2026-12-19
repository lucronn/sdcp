"""Read both live boards at the frame where the earlier player first lost its chain."""

import json

from verify_openings import HERE, board, contents


def check():
    pairs = json.loads((HERE / "games.json").read_bytes())
    changes = json.loads((HERE / "changes.json").read_bytes())
    settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]
    out = {}
    for layout, pair in pairs.items():
        cue = changes[layout]["first_move_difference"]
        reset = pair["control"]["collapses"][0]["frame"]
        assert cue < reset
        result = {}
        for role, summary in pair.items():
            source = contents(HERE / f"{role}-{layout}.tar.xz")
            rows = {
                r["frame"]: r
                for r in map(json.loads, source["turns.jsonl"].splitlines())
            }
            view = rows[reset]
            cells, _ = board(
                source["pictures/" + view["image_sha256"] + ".jpg"],
                settings[layout]["viewport"],
            )
            move, receipt = rows[cue], rows[cue + 4]["previous"]
            assert (
                receipt["tool"] == move["tool"]
                and receipt["ok"]
                and cue < receipt["run_frame"] <= cue + 4
            )
            result[role] = dict(
                action=move["tool"],
                params=move["params"],
                accepted=receipt["run_frame"],
                visible_length=len(cells),
                earlier_resets=sum(r["frame"] <= reset for r in summary["collapses"]),
                picture=view["image_sha256"],
            )
        assert result["control"]["visible_length"] == 1
        out[layout] = dict(
            first_changed_seconds=cue / 20,
            first_control_collapse_seconds=reset / 20,
            players=result,
        )
    return out


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
