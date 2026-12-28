"""Check board changes and the clicks that caused them on the original 20 Hz camera."""
from collections import deque
from hashlib import sha256
from io import BytesIO
import json
from runpy import run_path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def recording(folder):
    packets = json.loads((folder / "pictures.json").read_bytes())
    turns = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    images, clicks = [], deque()
    for index, (packet, turn) in enumerate(zip(packets, turns, strict=True)):
        frame = turn["frame"]
        require(frame == packet["frame"] == 4 * (index + 1) and len(packet["recent"]) == 4,
                f"Incomplete camera grid at {frame}")
        for seconds, image in packet["recent"]:
            require(seconds == (len(images) + 1) / 20, f"Wrong camera time at {frame}")
            images.append(image)
        require(images[-1] == packet["image"] == turn["image_sha256"], f"Different picture at {frame}")
        if turn["tool"] != "click":
            continue
        require(index + 1 < len(turns), f"Missing click receipt at {frame}")
        ack = turns[index + 1]["previous"]
        require(turn["params"].get("button", "left") == "left" and ack["tool"] == "click" and ack["ok"] is True
                and not any(ack.get(k) for k in ("error", "dropped", "notice", "replaced"))
                and frame < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == frame + 4,
                f"Invalid click receipt at {frame}")
        clicks.append(dict(request=frame, run_frame=ack["run_frame"], received_frame=ack["received_frame"],
                           acknowledged=ack["frame"], point=turn["params"], request_image=packet["image"]))
    return images, clicks


def positions(folder, images, read_board, opening):
    """Ignore pre-board pictures. Once visible, account for every change of position."""
    cache = {}
    previous = None
    for frame, image in enumerate(images, 1):
        if image not in cache:
            raw = (folder / "pictures" / (image + ".jpg")).read_bytes()
            require(sha256(raw).hexdigest() == image, f"Changed JPEG at {frame}")
            cache[image] = read_board(raw)
        board = cache[image]
        if previous is None and board != opening:
            continue
        require(board is not None and "?" not in board, f"Unreadable position at {frame}")
        if board != previous:
            yield dict(frame=frame, seconds=frame / 20, image=image, board=board)
            previous = board


def match_click(clicks, before, after):
    require(clicks, f"Placement without a click at {after['frame']}")
    click = clicks.popleft()
    require(before["frame"] <= click["request"] < click["acknowledged"] <= after["frame"],
            f"Click outside the player's turn at {after['frame']}")
    return click


def captures(folder, benchmarks, images, clicks):
    review = run_path(str(benchmarks / "disc-placement/assess.py"))
    moves = review["moves"]
    # Same 900 × 820 camera as the published fixed-depth opponent.
    grid = review["GRIDS"]["development"]
    left, top, pitch = grid
    opening = "." * 27 + "WB......BW" + "." * 27
    boards = positions(folder, images, lambda raw: review["cells"](raw, grid), opening)
    first = last = next(boards, None)
    history, passes = [], []
    side, other = "B", "W"
    for seen in boards:
        before, after = last["board"], seen["board"]
        choices = moves(before, side)
        if not choices:
            passes.append(dict(side=side, after_frame=last["frame"], before_frame=seen["frame"]))
            side, other = other, side
            choices = moves(before, side)
        cells = [cell for cell, result in choices.items() if result == after]
        require(len(cells) == 1, f"Unverified capture at {seen['frame']}")
        cell, = cells
        flips = [i for i in range(64) if i != cell and before[i] != after[i]]
        event = dict(seen, side=side, cell=cell, flips=flips)
        if side == "B":
            click = match_click(clicks, last, seen)
            row, column = divmod(cell, 8)
            require((click["point"]["x"] - left) // pitch == column
                    and (click["point"]["y"] - top) // pitch == row,
                    f"Click missed the pictured square at {seen['frame']}")
            event.update(click)
        history.append(event)
        last = seen
        side, other = other, side
    board = last["board"] if last else ""
    terminal = bool(last) and not moves(board, "B") and not moves(board, "W")
    black, white = board.count("B"), board.count("W")
    outcome = "unfinished"
    if terminal:
        outcome = "draw" if black == white else "player win" if black > white else "computer win"
    return dict(first=first, last=last, history=history, terminal=terminal, outcome=outcome,
                passes=passes, review_grid=list(grid), last_visible_count=dict(black=black, white=white))


def columns(folder, benchmarks, images, clicks):
    source = benchmarks / "four-in-a-row"
    review = run_path(str(source / "review.py"))
    judge = json.loads((source / "judge-cameras.json").read_bytes())["transfer"]
    pitch = judge["x"][1] - judge["x"][0]
    board = ["."] * 42
    boards = positions(folder, images, lambda raw: review["pictured"](BytesIO(raw), judge), board)
    first = last = next(boards, None)
    history = []
    winning = None
    outcome = "unfinished"
    for seen in boards:
        # One image can show both a drop and the computer's immediate answer.
        changed = [i for i in range(42) if board[i] != seen["board"][i]]
        require(len(changed) <= 2 and all(board[i] == "." for i in changed),
                f"Existing disc changed or too many additions at {seen['frame']}")
        while changed:
            require(outcome == "unfinished", f"Play after the terminal board at {seen['frame']}")
            side = ("player", "computer")[len(history) % 2]
            cells = [i for i in changed if seen["board"][i] == side and (i >= 35 or board[i + 7] != ".")]
            require(len(cells) == 1, f"Unverified drop at {seen['frame']}")
            cell, = cells
            row, column = divmod(cell, 7)
            event = dict(seen, side=side, row=row, column=column)
            if side == "player":
                click = match_click(clicks, last, seen)
                require(abs(click["point"]["x"] - judge["x"][column]) < pitch / 2
                        and judge["y"][0] - pitch / 2 < click["point"]["y"] < judge["y"][-1] + pitch / 2,
                        f"Click missed the pictured column at {seen['frame']}")
                event.update(click)
            history.append(event)
            changed.remove(cell)
            board[cell] = side
            winning = review["line"](board, side)
            if winning or "." not in board:
                outcome = side + " win" if winning else "draw"
        last = seen
    counts = dict(player=board.count("player"), computer=board.count("computer"))
    return dict(first=first, last=last, history=history, terminal=outcome != "unfinished", outcome=outcome,
                winning_cells=winning, last_visible_count=counts)


def score(case, folder, benchmarks):
    """Score pictured play only. The paired referee checks the title, SDK clock and start key."""
    evaluate, threshold = {"discs": (captures, 10), "columns": (columns, 4)}[case]
    images, clicks = recording(folder)
    result = evaluate(folder, benchmarks, images, clicks)
    require(not clicks, "Click without a confirmed player move")
    count = sum("request" in event for event in result["history"])
    first = result["first"] or {}
    return dict(result, case=case, player_moves=count, verified=count, passed=count >= threshold,
                first_board=first.get("frame"), opening=first.get("image"), win=result["outcome"] == "player win")
