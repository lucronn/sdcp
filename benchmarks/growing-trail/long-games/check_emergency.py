"""Check the recorded emergency presses against the original game pictures and receipts."""

import json
from audit import HERE, board, contents


def check():
    trace = json.loads((HERE / "fallback-uses.json").read_bytes())
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    ids = json.loads((HERE / "identity.json").read_bytes())
    directions = dict(
        ArrowUp=(0, -1), ArrowDown=(0, 1), ArrowLeft=(-1, 0), ArrowRight=(1, 0)
    )
    results = {}
    for layout, record in trace.items():
        files = contents(HERE / f"trial-{layout}.tar.xz")
        assert (
            json.loads(files["served.json"])["notebook"]
            == record["notebook"]
            == ids["candidate"]
        )
        rows = {
            r["frame"]: r for r in map(json.loads, files["turns.jsonl"].splitlines())
        }
        assert record["identical_decisions"] == len(rows)
        turns = record["turns"]
        assert [r["frame"] for r in turns] == sorted({r["frame"] for r in turns})
        assert len(turns) == record["emergency_presses"] <= record["fallback_checks"]
        blank, accepted = 0, 0
        for turn in turns:
            frame, key = turn["frame"], turn["key"]
            row = rows[frame]
            assert (
                row["image_sha256"] == turn["picture"]
                and row["tool"] == "press_key"
                and row["params"] == {"key": key}
            )
            cells, food = board(
                files["pictures/" + turn["picture"] + ".jpg"],
                protocol["settings"][layout]["viewport"],
            )
            assert (list(food) if food is not None else None) == turn["food"]
            assert tuple(turn["head"]) in cells
            blocked = turn["blocked"]
            assert blocked is None or tuple(blocked) in (
                cells | {tuple(turn["from_cell"])}
            )
            dx, dy = directions[key]
            x, y = turn["from_cell"]
            assert turn["open_side"] == [(x + dx) % 25, (y + dy) % 25]
            assert tuple(turn["open_side"]) not in cells
            blank += food is None
            next_row = rows.get(frame + 4)
            if next_row is not None:
                receipt = next_row["previous"]
                assert (
                    frame
                    < receipt["run_frame"]
                    <= receipt["received_frame"]
                    <= frame + 4
                    and receipt["frame"] == frame + 4
                    and receipt["ok"] is True
                    and receipt["tool"] == "press_key"
                )
                assert not any(
                    receipt.get(k) for k in ("error", "notice", "dropped", "replaced")
                )
                accepted += 1
        results[layout] = dict(
            replayed=record["identical_decisions"],
            emergency_presses=len(turns),
            food_temporarily_missing=blank,
            food_visible=len(turns) - blank,
            next_turn_receipts=accepted,
        )
    return results


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
