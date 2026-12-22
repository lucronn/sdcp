"""Reconcile the new actions and visible field with the original released game."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from make_probe import build

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "visible-help"
sys.path.insert(0, str(PARENT))
from score import CLOSED, Game, Observer, constraints, z3

FROZEN = "b8b4f18d6323bf543d8cd87038ece3cd7491dff09211d9ed92ee1242e618e27f"


def compare():
    baseline = Game(PARENT / "trial-d")
    game = Game(HERE / "first")
    observer = Observer(PARENT)
    end = baseline.jpegs[baseline.clock[max(baseline.clock)]]
    final = observer.read(end)
    assert final is not None and final.opened == 80 and final.flags_left == 17
    solved = observer.image(end)
    solver, hidden = constraints(final.board)
    assert len(hidden) == 20 and solver.check() == z3.sat
    assert all(solver.check(z3.Not(x)) == z3.unsat for x in hidden.values())
    assert all(final.board[i] == CLOSED for i in hidden)

    def read_flags(data):
        image = observer.image(data)
        found = set()
        for i in range(100):
            face = observer.face(image, i)
            if i not in hidden:
                if np.abs(face - observer.face(solved, i)).mean() > 4:
                    return None
                continue
            flag = np.abs(face - observer.flag).mean()
            plain = np.abs(face - observer.plain).mean()
            if flag < 6 and plain - flag > 9:
                found.add(i)
            elif plain > 6 or flag - plain < 9:
                return None
        return found

    assert read_flags(end) == set(final.flags)
    assert game.practice["seed"] == baseline.practice["seed"] == 1621889197
    assert game.practice["notebook_sha256"] == FROZEN
    assert len(game.turns) == len(baseline.turns) == 299
    cadence = game.organizer["cadence_stats"]
    assert cadence["replies"] == 299 and game.organizer["action_errors"] == 0
    assert not any(cadence[k] for k in ("dropped", "refused", "replaced", "reloads", "relaunches"))
    first_difference = next(
        i for i, (a, b) in enumerate(zip(game.turns, baseline.turns, strict=True))
        if (a["tool"], a["params"]) != (b["tool"], b["params"])
    )
    start = game.turns[first_difference]["frame"]
    assert all(game.clock[k] == baseline.clock[k] for k in range(1, start + 1))
    assert game.jpegs[game.clock[start]] == end
    labels = {key: read_flags(game.jpegs[key]) for key in set(game.clock[t] for t in range(start, max(game.clock) + 1))}
    moves = []
    after = [i for i in range(first_difference, len(game.turns)) if game.turns[i]["tool"] != "skip"]
    for n, i in enumerate(after):
        turn, receipt = game.turns[i], game.turns[i + 1]["previous"]
        assert turn["tool"] == receipt["tool"] == "click" and receipt["ok"] is True
        assert not any(receipt.get(k) for k in ("dropped", "replaced", "error"))
        tick, applied = turn["frame"], receipt["run_frame"]
        assert tick < applied <= game.turns[i + 1]["frame"]
        before = labels[game.clock[tick]]
        assert before is not None
        params = turn["params"]
        item = dict(frame=tick, applied=applied, before=game.clock[tick])
        if params == {"x": 250, "y": 650}:
            item["kind"] = "button"
        else:
            col, row = (params["x"] - 210) // 48, (params["y"] - 140) // 48
            assert 0 <= row < 10 and 0 <= col < 10
            cell = 10 * row + col
            assert cell in hidden and cell not in before
            item.update(kind="mark", cell=cell)
            limit = game.turns[after[n + 1]]["frame"] if n + 1 < len(after) else max(game.clock)
            match = next((t for t in range(applied, limit + 1) if labels[game.clock[t]] == before | {cell}), None)
            if n + 1 < len(after):
                assert match is not None, "Further input preceded a confirmed flag"
            item.update(response=match, after=game.clock[match] if match is not None else None)
        moves.append(item)
    assert moves and moves[0]["kind"] == "button"
    timeline = []
    last = None
    for tick in range(start, max(game.clock) + 1):
        key = game.clock[tick]
        if key != last:
            flags = labels[key]
            timeline.append(dict(tick=tick, picture=key, flags=len(flags) if flags is not None else None))
            last = key
    # The reading comes from the full, retained final picture. Locate the first
    # appearance of its lettering independently of the marker count and actions.
    witness = json.loads((HERE / "banner.json").read_bytes())
    assert game.clock[max(game.clock)] == witness["picture"]
    assert witness["text"] == "YOU WIN!" and witness["flags_left"] == 0
    terminal = observer.image(game.jpegs[witness["picture"]])
    x0, y0, x1, y1 = witness["box"]
    banner = terminal[y0:y1, x0:x1]
    blank = solved[y0:y1, x0:x1]
    assert np.abs(banner - blank).mean() > 10
    def has_banner(data):
        crop = observer.image(data)[y0:y1, x0:x1]
        marked = np.abs(crop - banner).mean() < 1
        empty = np.abs(crop - blank).mean() < 1
        assert marked != empty
        return marked
    presence = {key: has_banner(image) for key, image in game.jpegs.items()}
    assert not any(has_banner(image) for image in baseline.jpegs.values())
    banner_tick = next(t for t in sorted(game.clock) if presence[game.clock[t]])
    assert all(presence[key] == (t >= banner_tick) for t, key in game.clock.items())
    assert moves[-1]["response"] == banner_tick and labels[game.clock[banner_tick]] == set(hidden)
    assert len([m for m in moves if m["kind"] == "mark"]) == 17
    assert all(m["response"] is not None for m in moves if m["kind"] == "mark")
    return dict(
        win_banner=witness["text"], first_banner_tick=banner_tick, game_seconds_to_banner=banner_tick / 20,
        final_flags_left=witness["flags_left"],
        seed=game.practice["seed"], decisions=len(game.turns), camera_frames=len(game.clock),
        identical_camera_frames_through_intervention=start, previous_matching_decisions=first_difference,
        safe_squares_at_start=final.opened, proved_mines=len(hidden), flags_at_start=len(final.flags),
        raw_score=game.organizer["score"], saved_score=game.saved["score"],
        final_picture=game.clock[max(game.clock)], timeline=timeline, moves=moves,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        book = Path(folder) / "probe.ipynb"
        build(book)
        assert sha256(book.read_bytes()).hexdigest() == FROZEN
    result = compare()
    receipt = HERE / "result.json"
    if args.write:
        receipt.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(receipt.read_bytes())
    print(f"{result['decisions']} decisions, {len(result['moves'])} follow-up inputs, {len(result['timeline'])} distinct picture transitions")
