"""Read box and player positions and changed level headings from the original game pictures."""

import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image


def winning_letters(image):
    rgb = np.asarray(image, dtype=np.int16)
    r, g, b = rgb.transpose(2, 0, 1)
    mask = (g > r + 54) & (g > b + 48) & (g > 140)
    ys = np.flatnonzero(mask.any(axis=1))
    for strip in np.split(ys, np.flatnonzero(np.diff(ys) > 1) + 1):
        if len(strip) < 10:
            continue
        first, last = strip[0], strip[-1] + 1
        cols = np.flatnonzero(mask[first:last].any(axis=0))
        if cols[-1] - cols[0] < max(150, 4.5 * len(strip)):
            continue
        return Image.fromarray(mask[first:last, cols[0] : cols[-1] + 1]).resize(
            (235, 24), Image.Resampling.NEAREST
        )
    return None


@lru_cache(maxsize=1)
def winning_template():
    return np.asarray(
        Image.open(Path(__file__).with_name("win-glyph.png")).convert("1")
    )


def components(mask):
    points = set(zip(*np.nonzero(mask)))
    found = []
    while points:
        row, col = points.pop()
        todo = [(row, col)]
        left = right = col
        top = bottom = row
        while todo:
            y, x = todo.pop()
            left, right = min(left, x), max(right, x)
            top, bottom = min(top, y), max(bottom, y)
            for n in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if n in points:
                    points.remove(n)
                    todo.append(n)
        found.append(tuple(int(i) for i in (left, top, right + 1, bottom + 1)))
    return found


def square_centers(mask):
    return sorted(
        (round((l + r - 1) * 2), round((t + b - 1) * 2))
        for l, t, r, b in components(mask)
        if min(r - l, b - t) >= 3 and abs((r - l) - (b - t)) <= max(2, 0.15 * (r - l))
    )


def photograph(path, key, *, confirm_win_text=None):
    assert sha256(path.read_bytes()).hexdigest() == key
    with Image.open(path) as source:
        rgb = source.convert("RGB")
    pixels = np.asarray(rgb, dtype=np.int16)[::4, ::4]

    def near(color, tolerance):
        return np.max(abs(pixels - color), axis=2) < tolerance

    gold = square_centers(near((217, 174, 10), 11))
    green = square_centers(near((76, 205, 89), 11))
    player = square_centers(near((80, 153, 232), 14))
    goals = square_centers(near((205, 143, 126), 20))
    buttons = [
        b
        for b in components(near((76, 205, 89), 14))
        if b[2] - b[0] > 1.9 * (b[3] - b[1]) and b[3] - b[1] >= 6
    ]
    if not player:
        letters = winning_letters(rgb)
        if letters is not None:
            mask = np.asarray(letters)
            original = winning_template()
            if (
                np.count_nonzero(original & mask) / np.count_nonzero(original | mask)
                >= 0.94
            ):
                return dict(won=True)
            if confirm_win_text is not None and confirm_win_text(key):
                return dict(won=True)
    if len(buttons) != 1 or len(player) != 1 or not gold + green:
        raise ValueError(
            f"Unreadable game picture {key}: {len(buttons)} buttons, {len(player)} players"
        )
    left, top, _, _ = buttons[0]
    header = (
        rgb.crop((left * 4 - 3, top * 4 - 33, left * 4 + 107, top * 4 - 3))
        .convert("L")
        .point(lambda v: 255 if v > 148 else 0)
    )
    box = header.getbbox()
    if not box:
        raise ValueError(f"Missing level heading in {key}")
    cropped = header.crop(box)
    return dict(gold=gold, green=green, goals=goals, player=player[0], header=cropped)


def same_heading(a, b):
    if any(abs(x - y) > 2 for x, y in zip(a.size, b.size)):
        return False
    # JPEG quantization can change a few edge pixels of the small printed number.
    x = np.asarray(a) > 0
    y = np.asarray(b.resize(a.size, Image.Resampling.NEAREST)) > 0
    return np.count_nonzero(x != y) <= 6


def near_point(a, b):
    return abs(a[0] - b[0]) <= 4 and abs(a[1] - b[1]) <= 4


def reconcile_keys(rows, images, picture, win):
    """Match legal one-cell changes to accepted arrows in order, within two decisions."""
    directions = {
        (1, 0): "ArrowRight",
        (0, 1): "ArrowDown",
        (-1, 0): "ArrowLeft",
        (0, -1): "ArrowUp",
    }
    requests = []
    for row, following in zip(rows, rows[1:]):
        if row["tool"] == "press_key":
            requests.append(
                (row["frame"], following["previous"]["run_frame"], row["key"])
            )
    events = []
    distances = []
    previous = picture(images[1])
    for tick in range(2, len(images) + 1):
        current = picture(images[tick])
        if current.get("won"):
            if win and tick == win["frame"]:
                events.append((tick, win["key"], "final_push"))
            continue
        a, b = previous["player"], current["player"]
        old_boxes = previous["gold"] + previous["green"]
        new_boxes = current["gold"] + current["green"]
        previous = current

        def same(first, second):
            return len(first) == len(second) and all(
                any(near_point(p, q) for q in second) for p in first
            )

        if near_point(a, b):
            assert same(old_boxes, new_boxes)
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        assert (abs(dx) > 10 and abs(dy) <= 4) or (abs(dy) > 10 and abs(dx) <= 4)
        key = directions[
            (
                int(np.sign(dx)) if abs(dx) > 10 else 0,
                int(np.sign(dy)) if abs(dy) > 10 else 0,
            )
        ]
        distances.append(max(abs(dx), abs(dy)))
        line = 0
        pos = b
        while any(near_point(pos, q) for q in old_boxes):
            line += 1
            pos = (pos[0] + dx, pos[1] + dy)
        if line:
            assert same(
                [q for q in old_boxes if not near_point(q, b)] + [pos], new_boxes
            ), (tick, a, b)
        else:
            assert same(old_boxes, new_boxes), (tick, a, b, old_boxes, new_boxes)
        kind = "walk" if not line else "single_push" if line == 1 else "multiple_crates"
        events.append((tick, key, kind))
    if distances:
        assert max(distances) - min(distances) <= 6
        if win:
            assert min(distances) - 4 <= win["push_distance_px"] <= max(distances) + 4

    def match(reverse):
        events_in_order = reversed(events) if reverse else iter(events)
        available = iter(reversed(requests) if reverse else requests)
        assignment = []
        for tick, key, kind in events_in_order:
            for frame, ran, issued in available:
                if (
                    issued == key
                    and ran <= tick <= ran + 8
                    and (kind != "final_push" or frame == win["request"])
                ):
                    assignment.append(frame)
                    break
            else:
                raise ValueError(f"No ordered receipt for {kind} at frame {tick}")
        return list(reversed(assignment)) if reverse else assignment

    early, late = match(False), match(True)
    return dict(
        visual_changes=dict(Counter(kind for _, _, kind in events)),
        matched=len(early),
        uniquely_attributed=sum(a == b for a, b in zip(early, late, strict=True)),
        inputs_with_next_receipt=len(requests),
        inputs_without_matched_change=len(requests) - len(events),
    )


def audit(run, *, seconds=60, confirm_win_text=None, arrow_directions=None, include_history=False):
    if type(seconds) is not int or seconds < 1:
        raise ValueError("The practice duration must be a positive whole number of seconds")
    read = lambda name: json.loads((run / name).read_bytes())
    rows = list(map(json.loads, (run / "turns.jsonl").read_bytes().splitlines()))
    issued_keys = Counter(r["key"] for r in rows if r["tool"] == "press_key")
    if arrow_directions is not None:
        # The external referee expresses physical keys in pictured-board coordinates.
        # Keep issued_keys and the archived organizer receipts in physical coordinates.
        rows = [dict(r, key=arrow_directions[r["key"]]) if r["tool"] == "press_key" else r for r in rows]
    packets = read("pictures.json")
    practice = read("practice.json")
    official = read("gga_run_details.json")["per_game_results"][0]
    assert (
        len(rows)
        == len(packets)
        == practice["steps"]
        == official["cadence_stats"]["replies"]
    )
    if not include_history:
        assert len(rows) == seconds * 5 - 1
    assert (
        not practice["agent_errors"]
        and not official["action_errors"]
        and official["status"] == "ok"
    )
    assert not any(
        official["cadence_stats"][k]
        for k in ("refused", "dropped", "replaced", "relaunches", "reloads")
    )
    assert (
        practice["game_s"] == seconds
        and practice["wall_capped_s"] is None
        and official["score"] is None
    )
    assert not {"game_id", "title", "genre"}.intersection(packets[0]["info"])
    images = {}
    if include_history:
        camera = (run / "camera-requests.jsonl").read_bytes().splitlines()
        for context, row in zip(map(json.loads, camera), rows, strict=True):
            assert context["frame"] == row["frame"]
            for elapsed, key in context["history"]:
                tick = round(elapsed * 20)
                assert abs(tick - elapsed * 20) < 1e-5 and 0 < tick <= row["frame"]
                assert images.setdefault(tick, key) == key
    receipts = {r["frame"]:following["previous"] for r, following in zip(rows, rows[1:])}
    for i, (r, p) in enumerate(zip(rows, packets, strict=True)):
        frame = r["frame"]
        if include_history:
            assert frame % 4 == 0 and (not i or rows[i-1]["frame"] < frame)
        else:
            assert frame == 4 * (i + 1)
        assert r["frame"] == p["frame"] == frame and r["image_sha256"] == p["image"]
        assert [round(stamp * 20) for stamp, key in p["recent"]] == list(
            range(frame - 3, frame + 1)
        )
        for stamp, key in p["recent"]:
            assert images.setdefault(round(stamp * 20), key) == key
        assert images[frame] == p["image"]
        if i:
            a = r["previous"]
            assert a["ok"] and a["tool"] == rows[i - 1]["tool"] and a["frame"] == frame
            assert rows[i-1]["frame"] < a["run_frame"] <= a["received_frame"] <= frame
            assert not any(a.get(k) for k in ("error", "dropped", "replaced", "notice"))

    assert set(images) == set(range(1, seconds * 20 - 3))

    @lru_cache(maxsize=1024)
    def picture(key):
        return photograph(run / "pictures" / (key + ".jpg"), key, confirm_win_text=confirm_win_text)

    levels = []
    transitions = []
    previous = None
    win = None
    for tick, key in sorted(images.items()):
        current = picture(key)
        if current.get("won"):
            if win is None:
                recent = [
                    r for r in rows if r["frame"] < tick and r["tool"] == "press_key"
                ]
                final = recent[-1]
                request = final["frame"]
                reply = receipts[request]
                assert (
                    reply["tool"] == "press_key"
                    and request < reply["run_frame"] <= tick
                )
                before = picture(images[request])
                assert (
                    len(before["gold"]) == 1
                    and len(before["green"]) + 1 == levels[-1]["crates"]
                )
                p = before["player"]
                box = before["gold"][0]
                dx, dy = box[0] - p[0], box[1] - p[1]
                arrow = final["key"]
                axis = {
                    "ArrowLeft": (-1, 0),
                    "ArrowRight": (1, 0),
                    "ArrowUp": (0, -1),
                    "ArrowDown": (0, 1),
                }[arrow]
                distance = dx * axis[0] + dy * axis[1]
                assert (
                    distance > 20
                    and abs(dx - axis[0] * distance) <= 4
                    and abs(dy - axis[1] * distance) <= 4
                )
                assert any(
                    near_point(goal, (box[0] + dx, box[1] + dy))
                    for goal in before["goals"]
                )
                assert tick < max(images) and picture(images[tick + 1]).get("won")
                win = dict(
                    frame=tick,
                    seconds=tick / 20,
                    request=request,
                    applied=reply["run_frame"],
                    key=arrow,
                    push_distance_px=distance,
                    before=images[request],
                    after=key,
                    confirmed=images[tick + 1],
                    parked_before=len(before["green"]),
                    crates=levels[-1]["crates"],
                )
            continue
        assert win is None, "A new board followed the win screen; check it separately"
        changed = previous is None or not same_heading(
            previous["header"], current["header"]
        )
        if changed:
            if previous is not None:
                row = next(r for r in reversed(rows) if r["frame"] < tick)
                request = row["frame"]
                following = receipts[request]
                assert (
                    row["frame"] == request
                    and row["tool"] == "press_key"
                    and following["run_frame"] <= tick
                )
                transitions.append(
                    dict(
                        frame=tick,
                        request=request,
                        applied=following["run_frame"],
                        arrow=row["key"],
                        before=images[tick - 1],
                        after=key,
                        final_gold=previous["gold"],
                        final_goals=previous["goals"],
                        player=previous["player"],
                    )
                )
            levels.append(
                dict(
                    start=tick,
                    first=key,
                    crates=len(current["gold"] + current["green"]),
                    max_parked=0,
                    walks=0,
                    pushes=0,
                )
            )
        level = levels[-1]
        assert len(current["gold"] + current["green"]) == level["crates"]
        level["max_parked"] = max(level["max_parked"], len(current["green"]))
        if len(current["green"]) == level["crates"]:
            level.setdefault(
                "first_all_parked", dict(frame=tick, seconds=tick / 20, picture=key)
            )
            level["frames_all_parked"] = level.get("frames_all_parked", 0) + 1
        if not changed and previous:
            if not near_point(previous["player"], current["player"]):
                level["walks"] += 1
                if any(
                    near_point(current["player"], p)
                    for p in previous["gold"] + previous["green"]
                ):
                    level["pushes"] += 1
        previous = current
    outcomes = reconcile_keys(rows, images, picture, win)
    return dict(
        notebook=practice["notebook_sha256"],
        seed=practice["seed"],
        viewport=[packets[0]["info"][k] for k in ("width", "height")],
        replies=len(rows),
        frames=len(images),
        keys=dict(issued_keys),
        levels=levels,
        transitions=transitions,
        win=win,
        controls_with_following_picture=outcomes,
        organizer_score=practice["gateway_row"]["score"],
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    print(json.dumps(audit(cli.parse_args().run), indent=2))
