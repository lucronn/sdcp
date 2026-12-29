"""Compare two players on full, marked games with reproducible legal opponents."""
from hashlib import sha256
from pathlib import Path
from random import Random
from runpy import run_path


ROOT = Path(__file__).resolve().parent.parent
PICTURES = run_path(str(ROOT / "marked/positions.py"))
COUNT = 16


def setup(seed, number):
    # A stalled game must not change the pictures or the opponent in the next one.
    rng = Random(f"{seed}:game:{number}")
    size = rng.choice((32, 36, 40, 44, 48))
    layout = [size, rng.randint(14, 490 - size * 8), rng.randint(10, 402 - size * 8),
              list(rng.choice(PICTURES["SURFACES"])), list(rng.choice(PICTURES["MARKERS"])),
              rng.randint(88, 97)]
    return "BW"[number % 2], layout, rng


def render(layout, position, marker):
    size, x, y, field, dot, quality = layout
    return PICTURES["render"]((size, x, y, tuple(field), tuple(dot), quality), position, marker)


def cell(reply, layout):
    if reply == ["skip", {}]:
        return None
    tool, params = reply
    if (tool != "click" or set(params) != {"x", "y"}
            or any(type(coord) is not int for coord in params.values())):
        return -1
    try:
        return PICTURES["cell_index"](params, layout)
    except AssertionError:
        return -1


def play(seed, number, player, moves):
    side, layout, rng = setup(seed, number)
    controller = player["new_game"](side)
    position, turn = PICTURES["START"], "B"
    previous = marker = None
    history = []
    # At most 60 placements plus one last observation of the finished board.
    for frame in range(4, 245, 4):
        choices = moves(position, turn)
        passed = None
        if not choices:
            turn = "W" if turn == "B" else "B"
            choices = moves(position, turn)
            if choices:
                passed = "W" if turn == "B" else "B"
            else:
                turn = None
        jpeg = render(layout, position, marker)
        packet = player["packet"](jpeg, frame, previous)
        receipt = dict(packet.last_action)
        reply = list(controller.board_move(packet, None))
        choice = cell(reply, layout)
        row = dict(frame=frame, position=position, marker=marker, passed=passed, turn=turn,
                   image=sha256(jpeg).hexdigest(), receipt=receipt, reply=reply, move=None)
        history.append(row)
        if choice is not None and (turn != side or choice not in choices):
            break
        if turn is None or (turn == side and choice is None):
            break
        marker = choice if turn == side else rng.choice(sorted(choices))
        row["move"] = marker
        previous = reply[0]
        position = choices[marker]
        turn = "W" if turn == "B" else "B"
    return dict(number=number, side=side, layout=layout, history=history)


def grade(game, seed, number, moves):
    """Reconstruct every picture, accepted click, pass and flip outside the player."""
    side, layout, rng = setup(seed, number)
    assert (game["number"], game["side"], game["layout"]) == (number, side, layout)
    history = game["history"]
    assert 1 <= len(history) <= 61
    position = PICTURES["START"]
    next_side, marker, passes, played = "B", None, 0, 0
    for i, row in enumerate(history):
        frame = 4 * (i + 1)
        assert (row["frame"], row["position"], row["marker"]) == (frame, position, marker)
        assert row["image"] == sha256(render(layout, position, marker)).hexdigest()
        receipt = {} if not i else dict(tool=history[i - 1]["reply"][0], ok=True, frame=frame,
                                        run_frame=frame-3, received_frame=frame-2)
        assert row["receipt"] == receipt
        other = "BW".replace(next_side, "")
        available = {color: moves(position, color) for color in "BW"}
        turn = next_side if available[next_side] else other if available[other] else None
        passed = next_side if turn == other else None
        assert row["turn"] == turn and row["passed"] == passed
        passes += int(passed is not None)
        target = cell(row["reply"], layout)
        if target is not None and (turn != side or target not in available[side]):
            end = "illegal"
        elif not turn:
            end = "finished"
        elif turn == side and target is None:
            end = "stalled"
        else:
            assert i < len(history) - 1, "Missing response after a placement"
            marker = target if turn == side else rng.choice(sorted(available[turn]))
            assert row["move"] == marker
            position = available[turn][marker]
            next_side = "BW".replace(turn, "")
            played += int(turn == side)
            continue
        assert i == len(history) - 1 and row["move"] is None
        own, rival = position.count(side), position.count("BW".replace(side, ""))
        result = None
        if end == "finished":
            assert not available["B"] and not available["W"]
            result = "win" if own > rival else "draw" if own == rival else "loss"
        return dict(number=number, side=side, end=end, result=result, own=own, rival=rival,
                    played=played, passes=passes, moves=i, turns=len(history))
    raise ValueError("Incomplete game")


def report(games, seed, moves):
    assert len(games) == COUNT
    rows = [grade(game, seed, i, moves) for i, game in enumerate(games)]
    return dict(games=rows, finished=sum(row["end"] == "finished" for row in rows),
                stalled=sum(row["end"] == "stalled" for row in rows),
                illegal=sum(row["end"] == "illegal" for row in rows),
                outcomes={key: sum(row["result"] == key for row in rows) for key in ("win", "loss", "draw")},
                moves=sum(row["played"] for row in rows), turns=sum(row["turns"] for row in rows))


def compare(before, after, seed, moves):
    for record in (before, after):
        assert record["seed"] == seed
        assert record["report"] == report(record["games"], seed, moves)
    gained, lost, first = [], [], []
    for i, (old, new) in enumerate(zip(before["games"], after["games"], strict=True)):
        changed = None
        for a, b in zip(old["history"], new["history"]):
            if a["reply"] != b["reply"]:
                assert all(a[key] == b[key] for key in a if key not in {"reply", "move"})
                changed = a["frame"]
                break
            assert a == b
        if changed is None:
            assert old == new
        first.append(changed)
        was_done = before["report"]["games"][i]["end"] == "finished"
        done = after["report"]["games"][i]["end"] == "finished"
        if was_done != done:
            (gained if done else lost).append(i)
    control, candidate = before["report"], after["report"]
    passed = (candidate["finished"] >= 12 and not lost and not candidate["illegal"]
              and (control["stalled"] == 0 or candidate["finished"] > control["finished"]))
    return dict(seed=seed, count=COUNT, first_difference=first, completed_extra=gained,
                lost=lost, previous=control, current=candidate, passed=passed)
