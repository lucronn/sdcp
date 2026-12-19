"""Verify the ten-minute pair and the first twenty reconstructed rows of the trial."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import check, contents, history
from measure import board


def pile_before_loss(role, result, size):
    """Find the pictured pile just before the final piece entered from the top."""
    stop = result["terminal"]["frame"]
    files = contents(HERE / f"{role}-long.tar.xz")
    pictures = history(files)
    last = pictures[stop - 1]
    entry = stop - 1
    while entry > 1 and pictures.get(entry - 1) == last:
        entry -= 1

    def read(frame):
        cells, banner = board(files["pictures/" + pictures[frame] + ".jpg"], size)
        assert not banner
        return cells

    pile = read(entry - 1)
    field = read(entry)
    entering = field - pile
    rows = result["rows_reconstructed"]
    assert rows == result["pictured_row_clears"]
    assert pile < field and 0 < len(entering) <= 4 and all(r == 0 for r, c in entering)
    # At this point at most four of the visible cells can still be falling.
    # Each fixed piece contributed four squares and each verified row removed ten.
    possible = [
        fixed
        for fixed in range(len(field) - 4, len(field) + 1)
        if (fixed + 10 * rows) % 4 == 0
    ]
    assert possible == [len(pile)]
    holes = sum(
        (r, c) not in pile and any((above, c) in pile for above in range(r))
        for r in range(20)
        for c in range(10)
    )
    return dict(
        pieces_placed=(len(pile) + 10 * rows) // 4,
        fixed_cells=len(pile),
        covered_holes=holes,
        highest_occupied_row=min(r for r, _ in pile),
        pile_frame=entry - 1,
        pile_picture=pictures[entry - 1],
        entering_cells=sorted(entering),
        entry_frame=entry,
        last_uncovered_picture=last,
        first_game_over_frame=stop,
    )


def endurance():
    rules = json.loads((HERE / "protocol.json").read_bytes())
    assert rules["seconds"] == 600 and rules["min_rows_per_game"] == 20
    game = check(HERE)["games"]["long"]
    original = json.loads((HERE.parent / "games.json").read_bytes())
    assert game["trial"]["seed"] not in {
        r["trial"]["seed"] for r in original["games"].values()
    }
    timeline = {}
    final_piles = {}
    for role, result in game.items():
        if result["terminal"]:
            final_piles[role] = pile_before_loss(
                role, result, rules["settings"]["long"]["info"]["viewport"]
            )
        else:
            final_piles[role] = result["ending_pile"]
        rows = 0
        milestones = []
        for event in result["row_witnesses"]:
            if not event["verified"]:
                continue
            assert (
                not result["terminal"] or event["frame"] < result["terminal"]["frame"]
            )
            rows += len(event["rows"])
            milestones.append(
                dict(frame=event["frame"], seconds=event["seconds"], rows=rows)
            )
        assert rows == result["rows_reconstructed"]
        timeline[role] = dict(
            clears=milestones,
            time_to_twenty_s=next(
                (m["seconds"] for m in milestones if m["rows"] >= 20), None
            ),
        )
    return dict(
        game=game,
        final_piles=final_piles,
        timeline=timeline,
        reached_twenty_before_game_over=timeline["trial"]["time_to_twenty_s"]
        is not None,
    )


if __name__ == "__main__":
    print(json.dumps(endurance(), indent=2))
