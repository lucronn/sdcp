"""Exercise the installed sliding player on displaced and stationary JPEG grids."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, __version__ as pillow_version

import agent
import merge_board
import test_motion
import test_sliding_tiles


# The two equal faces slide down separate lanes. The next settled picture
# includes exactly one newly spawned 2 at index 5.
# Each row gives the starting cells, the expected direction and the final cells.
DOWN = ((2, 3), "ArrowDown", (14, 15, 5))
UP = ((12, 13), "ArrowUp", (0, 1, 5))
LEFT = ((11, 15), "ArrowLeft", (8, 12, 5))
RIGHT = ((8, 12), "ArrowRight", (11, 15, 5))
SHIFTS = (("down20", DOWN, 0, 20), ("up20", UP, 0, -20),
          ("left20", LEFT, -20, 0), ("right20", RIGHT, 20, 0))
SCALES = (78, 94, 98, 102, 106, 116)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def picture(occupied, unreadable=False, dx=0, dy=0, percent=100):
    numbers = [2 if i in occupied else 0 for i in range(16)]
    if unreadable:
        numbers[0] = "X"
    image = test_sliding_tiles.picture(numbers, origin=(60, 60))
    draw = ImageDraw.Draw(image)
    for i in range(4, 16):
        if i not in occupied:
            x = 60 + i % 4 * 70
            y = 60 + i // 4 * 70
            draw.rounded_rectangle((x, y, x + 63, y + 63), radius=3, fill="#d4c7ab")
    # Keep the viewport and surround fixed. Scale the board about its own center.
    board = image.crop((60, 60, 334, 334))
    half = round(137 * percent / 100)
    if percent != 100:
        board = board.resize((2 * half, 2 * half), Image.Resampling.LANCZOS)
    result = Image.new("RGB", image.size, "#34435c")
    result.paste(board, (197 - half + dx, 197 - half + dy))
    return result


def packet(current, earlier=None):
    return [current, earlier if earlier is not None else current, current, current]


def request(player, frame, previous, images):
    obs = test_motion.receipt(frame, previous)
    if frame == 4:
        obs.last_action = {}
    obs.frames = [((frame - 3 + i) / 20, jpeg) for i, jpeg in enumerate(images)]
    obs.image = images[-1]
    image = agent.game_thumbnail(obs.image, 512)
    tool, params = player.decide(image, frame / 20, obs)
    return dict(frame=frame, tool=tool, params=params, settling=player.settling is not None)


def exercise(name, layout, samples, recovery=None):
    occupied, key, settled = layout
    player = agent.SlidingPuzzle(agent.ARROWS)
    initial = packet(test_motion.jpeg(picture(occupied)))
    first = request(player, 4, None, initial)
    ack = request(player, 8, first["tool"], initial)
    probe = request(player, 12, ack["tool"], samples)
    started = (first["tool"] == "press_key" and first["params"].get("key") == key
               and ack["tool"] == "skip" and not ack["settling"])
    row = dict(name=name, started=started, replies=[first, ack, probe],
               packet_sha256=[sha256(jpeg).hexdigest() for jpeg in samples])
    if recovery is None:
        # Genuine tile travel, with the outer grid stationary.
        row["correct"] = (started and probe["tool"] == "press_key"
                          and probe["params"].get("key") == "ArrowLeft" and probe["settling"])
        return row

    ranks = tuple(1 if i in settled else 0 for i in range(16))
    direction = merge_board.merge_direction(ranks)
    if direction is None:
        raise RuntimeError(f"Missing native direction for {name}")
    expected = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")[direction]
    resumed = request(player, 16, probe["tool"], packet(recovery))
    row["replies"].append(resumed)
    row["recovery_key"] = expected
    row["false_early"] = probe["tool"] == "press_key" or probe["settling"]
    row["recovered"] = (resumed["tool"] == "press_key" and resumed["params"].get("key") == expected
                        and not resumed["settling"])
    row["correct"] = started and probe["tool"] == "skip" and not probe["settling"] and row["recovered"]
    return row


def displacements():
    for name, layout, dx, dy in SHIFTS:
        yield name, layout, dict(dx=dx, dy=dy)
    for percent in SCALES:
        yield f"scale{percent}", UP, dict(percent=percent)


def negatives():
    for name, layout, change in displacements():
        occupied, _, settled = layout
        still = test_motion.jpeg(picture(occupied, unreadable=True))
        for hidden, earlier in product((False, True), repeat=2):
            displaced = test_motion.jpeg(picture(occupied, hidden, **change))
            samples = packet(still, displaced) if earlier else packet(displaced)
            # If only frame 10 moved, the grid was already back by frame 12.
            recovered = picture(settled) if earlier else picture(settled, **change)
            label = "unreadable" if hidden else "readable"
            where = "earlier" if earlier else "current"
            yield exercise(f"{name}_{label}_{where}", layout, samples, test_motion.jpeg(recovered))


def controls():
    source = picture(DOWN[0])
    moving = picture(())
    moving.paste(source.crop((200, 60, 334, 124)), (200, 80))
    moving = test_motion.jpeg(moving)
    still = test_motion.jpeg(picture(DOWN[0], unreadable=True))
    recovery = test_motion.jpeg(picture(DOWN[2]))
    yield exercise("aligned_current", DOWN, packet(moving))
    yield exercise("aligned_earlier", DOWN, packet(still, moving))
    yield exercise("missing_earlier", DOWN, packet(still, b""), recovery)
    yield exercise("corrupt_earlier", DOWN, packet(still, b"corrupt"), recovery)


def evaluate():
    engine = merge_board._engine()
    if engine is None:
        raise RuntimeError("Required native merge planner unavailable")
    rows = list(negatives())
    checks = list(controls())
    summary = dict(cases=len(rows), correct=sum(row["correct"] for row in rows),
                   false_early=sum(row["false_early"] for row in rows),
                   recovered=sum(row["recovered"] for row in rows),
                   controls=len(checks), controls_correct=sum(row["correct"] for row in checks),
                   passed=all(row["correct"] for row in rows + checks))
    return dict(summary=summary, rows=rows, controls=checks, fps=20, grid=4,
                python=sys.version.split()[0], pillow=pillow_version, referee=digest(__file__),
                native=digest(engine[0]._name), agent=digest(agent.__file__),
                helpers={m.__name__: digest(m.__file__) for m in
                         (merge_board, test_motion, test_sliding_tiles)})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    with args.output.open("x") as output:
        try:
            report = evaluate()
        except Exception as exc:
            print(json.dumps(dict(passed=False, error=str(exc), exception=type(exc).__name__)), file=output)
            raise
        print(json.dumps(report, indent=2), file=output)
    print(json.dumps(report["summary"]))
    if not report["summary"]["passed"]:
        raise SystemExit(1)
