"""Check the partial-board rules against complete independently generated legal game histories."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from random import Random
import json
import sys

from audit import brackets


def board_move(board, side, target, lines):
    result = list(board)
    for line in lines:
        for cell in line:
            result[cell] = side
    return "".join(result)


def boards(seed):
    random = Random(seed)
    board = "." * 27 + "WB" + "......" + "BW" + "." * 27
    side = "B"
    passed = False
    while True:
        options = {i: lines for i in range(64) if (lines := brackets(board, i, side))}
        if not options:
            if passed:
                return
            passed = True
            side = "W" if side == "B" else "B"
            continue
        passed = False
        target = random.choice(sorted(options))
        after = board_move(board, side, target, options[target])
        yield board, side, target, after
        board = after
        side = "W" if side == "B" else "B"


def project(board, side, mask):
    return tuple(
        sum(1 << i for i, ch in enumerate(board) if ch == color and mask & (1 << i))
        for color in (side, "W" if side == "B" else "B")
    )


def check(source):
    sys.path.insert(0, str(source))
    from clipped_board import after_click, saw_opponent, choose_visible
    from disc_board import legal

    masks = [
        sum(1 << (8 * y + x) for y in rows for x in cols)
        for rows, cols in (
            (range(7), range(7)),
            (range(1, 8), range(1, 8)),
            (range(8), range(6)),
            (range(1, 8), range(8)),
        )
    ]
    counts = Counter()
    for seed in range(24):
        history = list(boards(seed))
        for index, ((board, side, move, after), (_, opponent, reply, after_reply)) in enumerate(
            zip(history, history[1:])
        ):
            if side == opponent:
                counts["passes"] += 1
                continue
            for mask in masks:
                own, other = project(board, side, mask)
                partial = "".join(ch if mask & 1 << i else "?" for i, ch in enumerate(board))
                pictured = sum(1 << i for i in range(64) if brackets(partial, i, side))
                assert legal(own, other) & mask == pictured
                counts["positions_checked"] += 1
                if index % 8 == 0:
                    choice = choose_visible(own, other, mask)
                    assert (choice != 0) == bool(pictured) and (
                        not choice or choice & pictured == choice
                    )
                    counts["choices_checked"] += 1
                if not pictured & 1 << move:
                    continue
                possible = after_click(own, other, 1 << move, mask)
                true_own = project(after, side, mask)
                assert true_own in possible and not saw_opponent(possible, true_own, mask)
                counts["own_moves_checked"] += 1
                true_reply = project(after_reply, side, mask)
                observed = saw_opponent(possible, true_reply, mask)
                assert observed == (true_reply not in possible)
                if not observed:
                    counts["ambiguous_responses_withheld"] += 1
                elif not mask & 1 << reply:
                    counts["hidden_placements_with_visible_flips"] += 1
                else:
                    counts["visible_responses_recognized"] += 1
    assert counts["ambiguous_responses_withheld"] and counts["hidden_placements_with_visible_flips"]
    return dict(reference_games=24, visible_regions=len(masks), **counts)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = check(args.source.resolve())
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
