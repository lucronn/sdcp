"""Verify both pairs of matches and reconstruct completed rows from nearby pictures."""

from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import board, contents, measure_episode


def history(files):
    return {
        round(t * 20): key
        for row in json.loads(files["pictures.json"])
        for t, key in row["recent"]
    }


def pictured_outcomes(files, size, events, terminal):
    timeline = history(files)

    @cache
    def read(key):
        return board(files["pictures/" + key + ".jpg"], size)[0]

    witnesses = [reconstruct(timeline, read, event) for event in events]
    end = None if terminal else ending(timeline, read, events)
    return witnesses, end


def separated(cells):
    top = {p for p in cells if p[0] < 4}
    pile = cells - top
    if (
        0 < len(top) <= 4
        and min(r for r, _ in top) == 0
        and pile
        and min(r for r, _ in pile) > max(r for r, _ in top) + 1
    ):
        return pile
    return None


def ending(timeline, read, events):
    final = max(timeline)
    for tick in sorted(timeline, reverse=True):
        pile = separated(read(timeline[tick]))
        if pile is None:
            continue
        remainder = [read(timeline[t]) for t in range(tick, final + 1) if t in timeline]
        if not all(pile <= cells and len(cells - pile) <= 4 for cells in remainder):
            return None
        if not read(timeline[final]) - pile:
            return None
        holes = sum(
            (r, c) not in pile and any((above, c) in pile for above in range(r))
            for r in range(20)
            for c in range(10)
        )
        removed = sum(event["rows"] for event in events) * 10
        total = len(pile) + removed
        assert total % 4 == 0
        return dict(
            entry_frame=tick,
            entry_picture=timeline[tick],
            final_picture=timeline[final],
            fixed_cells=len(pile),
            removed_cells=removed,
            pieces_placed=total // 4,
            covered_holes=holes,
            highest_occupied_row=min(r for r, _ in pile),
        )
    return None


def reconstruct(timeline, read, clearing):
    tick = clearing["frame"]
    assert (timeline[tick - 1], timeline[tick]) == (
        clearing["before"],
        clearing["after"],
    )
    after = read(timeline[tick])
    for moved in range(tick - 1, max(0, tick - 24), -1):
        if moved not in timeline:
            continue
        # The next piece can appear one frame before the pile redraws. Anchor
        # the pile to an entry at or before the candidate *piece* picture.
        for born in range(moved, 0, -1):
            if born not in timeline:
                continue
            pile = separated(read(timeline[born]))
            if pile is not None:
                break
        else:
            continue
        full = read(timeline[moved])
        piece = full - pile
        if len(piece) != 4 or not pile <= full:
            continue
        landing = set(piece)
        while all(r + 1 < 20 and (r + 1, c) not in pile for r, c in landing):
            landing = {(r + 1, c) for r, c in landing}
        placed = pile | landing
        rows = [r for r in range(20) if all((r, c) in placed for c in range(10))]
        if len(rows) != clearing["rows"]:
            continue
        remains = {
            (r + sum(y > r for y in rows), c) for r, c in placed if r not in rows
        }
        new = after - remains
        if not remains <= after or len(new) > 4 or any(r > 3 for r, _ in new):
            continue
        return dict(
            verified=True,
            frame=tick,
            seconds=tick / 20,
            rows=rows,
            prior_pile_frame=born,
            prior_pile_picture=timeline[born],
            piece_frame=moved,
            piece_picture=timeline[moved],
            piece=sorted(piece),
            landing=sorted(landing),
            observed_at_final_position=piece == landing,
            earlier_columns={
                str(y): sorted(c for r, c in pile if r == y) for y in rows
            },
            filled_columns={
                str(y): sorted(c for r, c in landing if r == y) for y in rows
            },
            before=clearing["before"],
            after=clearing["after"],
        )
    return dict(
        frame=tick,
        verified=False,
        reason="Adjacent lower field did not match the displayed pile and piece",
    )


def check(directory=HERE):
    protocol = json.loads((directory / "protocol.json").read_bytes())
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert ids["parent"] == protocol["parent"]
    games, criteria = {}, {}
    for name, setting in protocol["settings"].items():
        games[name] = {}
        for role, identity, agent in (
            ("control", ids["parent"], ids["parent_agent"]),
            ("trial", ids["candidate"], ids["agent"]),
        ):
            path = directory / f"{role}-{name}.tar.xz"
            rules = dict(
                notebook=identity,
                game=setting["id"],
                day=setting["day"],
                seconds=protocol["seconds"],
                rules=setting["info"],
            )
            summary = measure_episode(path, rules)
            files = contents(path)
            served = json.loads(files["served.json"])
            assert served["agent"] == agent
            assert served.get("falling_blocks") == (
                ids["module"] if role == "trial" else None
            )
            receipt = json.loads(files["practice.json"])
            summary["errors"] = {
                k: receipt[k] for k in ("agent_errors", "refused", "dropped")
            }
            witnesses, summary["ending_pile"] = pictured_outcomes(
                files,
                setting["info"]["viewport"],
                summary["clears"],
                summary["terminal"],
            )
            summary["row_witnesses"] = witnesses
            summary["rows_reconstructed"] = sum(
                len(w["rows"]) for w in witnesses if w["verified"]
            )
            summary["first_clear"] = witnesses[0] if witnesses else None
            games[name][role] = {
                k: v
                for k, v in summary.items()
                if k not in ("placements", "sequence_segments")
            }
        old, new = games[name]["control"], games[name]["trial"]
        assert old["seed"] == new["seed"] and old["opening"] == new["opening"]
        criteria[name + "_rows"] = (
            new["rows_reconstructed"] >= protocol["min_rows_per_game"]
            and new["rows_reconstructed"] > old["pictured_row_clears"]
        )
        criteria[name + "_survival"] = not new["terminal"] or bool(
            old["terminal"] and new["terminal"]["frame"] >= old["terminal"]["frame"]
        )
        criteria[name + "_commands"] = not any(new["errors"].values())
    assert len({g["trial"]["seed"] for g in games.values()}) == len(games)
    return dict(
        games=games, criteria=criteria, gameplay_screen_passed=all(criteria.values())
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
