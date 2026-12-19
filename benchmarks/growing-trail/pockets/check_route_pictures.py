"""Independently recount both open regions on every changed route in the real games."""

import json
from verify_openings import HERE, board, contents, empty_region, neighbor

DIRECTIONS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")


def check():
    ids = json.loads((HERE / "identity.json").read_bytes())
    settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]
    result = {}
    for duration, prefix in (("four", "trial"), ("ten", "ten")):
        trace = json.loads((HERE / f"{duration}-route-checks.json").read_bytes())
        layouts = {}
        for name, setting in settings.items():
            record = trace[name]
            files = contents(HERE / f"{prefix}-{name}.tar.xz")
            assert (
                record["notebook"]
                == json.loads(files["served.json"])["notebook"]
                == ids["candidate"]
            )
            rows = {
                r["frame"]: r
                for r in map(json.loads, files["turns.jsonl"].splitlines())
            }
            changed = record["changes"]
            assert record["identical"] == len(rows)
            assert (
                len(changed)
                == record["changed_routes"]
                <= record["tested_routes"]
                <= len(rows)
            )
            assert [r["frame"] for r in changed] == sorted(
                {r["frame"] for r in changed}
            )
            pressed = 0
            for turn in changed:
                frame = turn["frame"]
                row = rows[frame]
                assert turn["picture"] == row["image_sha256"]
                occupied, food = board(
                    files["pictures/" + row["image_sha256"] + ".jpg"],
                    setting["viewport"],
                )
                assert len(occupied) == turn["body"] and list(food) == turn["food"]
                start = tuple(turn["start"])
                blocked = occupied | {start}
                sizes = [
                    len(
                        empty_region(
                            neighbor(start, DIRECTIONS.index(turn[k])), blocked
                        )
                    )
                    for k in ("intended", "selected")
                ]
                assert sizes == [turn["open_before"], turn["open_after"]]
                assert sizes[0] < len(occupied) <= sizes[1]
                assert turn["actual"] == row["tool"] and row["tool"] in (
                    "skip",
                    "press_key",
                )
                if row["tool"] == "press_key":
                    assert row["params"] == {"key": turn["selected"]}
                    pressed += 1
                else:
                    assert row["params"] == {}
                next_row = rows.get(frame + 4)
                if next_row:
                    receipt = next_row["previous"]
                    assert receipt["ok"] and receipt["tool"] == row["tool"]
                    assert not any(
                        receipt.get(k)
                        for k in ("error", "notice", "dropped", "replaced")
                    )
            layouts[name] = dict(
                replayed=len(rows),
                changes=len(changed),
                presses=pressed,
                kept_direction=len(changed) - pressed,
            )
        result[duration] = layouts
    return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
