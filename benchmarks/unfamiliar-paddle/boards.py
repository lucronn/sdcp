"""Read board resets from Breakout's bricks, ball and printed life count."""

from io import BytesIO
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from check_external import HERE, contents


def timeline(files):
    packets = json.loads(files["pictures.json"])
    return sorted({t: key for packet in packets for t, key in packet["recent"]}.items())


def blue(jpeg):
    with Image.open(BytesIO(jpeg)) as im:
        board = np.asarray(im.convert("RGB").crop((160, 0, 640, 320)), dtype=np.int16)
    red, green, blue = board.transpose(2, 0, 1)
    return (blue - red > 65) & (green - red > 40)


def digits():
    # The three full printed numerals can be inspected in lives.png.
    result = {}
    for number, role, stamp in (
        (1, "baseline", 20.8),
        (2, "short", 0.2),
        (3, "short", 29.8),
    ):
        f = contents(HERE / "games" / (role + "-a.tar.xz"))
        key = dict(timeline(f))[stamp]
        result[number] = blue(f["pictures/" + key + ".jpg"])[4:22, 460:473]
    return result


def draw():
    labels = digits()
    files = contents(HERE / "games" / "short-a.tar.xz")
    observations = check_board(files, labels)
    (reset,) = [
        event for event in observations["resets"] if event["cause"] == "last brick"
    ]
    image = Image.new("RGB", (1004, 500), "#172027")
    pen = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=22)
    small = ImageFont.load_default(size=16)
    pen.text((16, 10), "Breakout  /  The last brick", fill="white", font=font)
    last_time = max(
        t for t, key in timeline(files) if key == reset["before"] and t < reset["time"]
    )
    assert (
        reset["previous_bricks"] == 1
        and reset["previous_lives"] == 2
        and reset["lives_after"] == 3
    )
    for i, (field, caption) in enumerate(
        (
            ("before", f"{last_time:.2f} s   /   One brick and two lives"),
            ("after", f"{reset['time']:.2f} s   /   Fresh board and three lives"),
        )
    ):
        with Image.open(
            BytesIO(files["pictures/" + reset[field] + ".jpg"])
        ) as original:
            image.paste(original.crop((160, 0, 640, 320)), (14 + i * 498, 74))
        pen.text((15 + i * 498, 47), caption, fill="#c8ddd9", font=small)
    pen.text(
        (16, 419), "Printed life counts used by the checker", fill="white", font=small
    )
    for i, (role, t) in enumerate(
        (("baseline", 20.8), ("short", 0.2), ("short", 29.8))
    ):
        source = contents(HERE / "games" / (role + "-a.tar.xz"))
        key = dict(timeline(source))[t]
        with Image.open(BytesIO(source["pictures/" + key + ".jpg"])) as original:
            strip = original.crop((573, 3, 635, 23)).resize(
                (124, 40), Image.Resampling.NEAREST
            )
        image.paste(strip, (416 + i * 190, 412))
    image.save(HERE / "lives.png")


def read(jpeg, labels):
    ink = blue(jpeg)
    mask = ink[4:22, 460:473]
    losses = sorted(
        (np.count_nonzero(mask != reference), label)
        for label, reference in labels.items()
    )
    lives = (
        losses[0][1]
        if losses[0][0] <= 12 and losses[1][0] - losses[0][0] >= 9
        else None
    )
    present = []
    # Every surviving brick fills this interior. A ball cannot fill 48 by 12 pixels.
    for x in (30, 115, 200, 285, 370):
        for y in (30, 60, 90):
            if ink[y + 4 : y + 16, x + 13 : x + 61].mean() > 0.85:
                present.append((x, y))
    # Exclude the drawn brick faces, paddle and printed HUD from the ball search.
    field = ink.copy()
    field[:24] = False
    field[310:] = False
    for x, y in present:
        field[y - 2 : y + 22, x - 2 : x + 77] = False
    ys, xs = np.nonzero(field)
    ball = None
    if len(xs) >= 6 and np.ptp(xs) <= 23 and np.ptp(ys) <= 23:
        ball = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return dict(lives=lives, bricks=present, ball=ball)


def check_board(files, labels):
    pictures = timeline(files)
    cache = {}
    rows = []
    for t, key in pictures:
        if key not in cache:
            cache[key] = read(files["pictures/" + key + ".jpg"], labels)
        rows.append(dict(t=t, key=key, **cache[key]))
    resets = []
    decreases = []
    for previous, current in zip(rows, rows[1:]):
        if current["t"] - previous["t"] > 0.051:
            continue
        old, new = previous["lives"], current["lives"]
        if old is not None and new is not None and old == new + 1:
            decreases.append(dict(time=current["t"], before=old, after=new))
        if not (0 < len(previous["bricks"]) < 15 and len(current["bricks"]) == 15):
            continue
        face = previous["bricks"]
        ball = previous["ball"]
        kind = "unresolved"
        if ball and old is not None and new == 3:
            if len(face) == 1:
                x, y = face[0]
                # The last ball cap must touch the last brick within the
                # two pixels removed around its face to suppress JPEG ringing.
                gap = max(
                    0, x - ball[2], ball[0] - (x + 74), y - ball[3], ball[1] - (y + 19)
                )
                if gap <= 4:
                    kind = "last brick"
            if old == 1 and ball[3] >= 304:
                kind = "last life"
        resets.append(
            dict(
                time=current["t"],
                cause=kind,
                previous_lives=old,
                previous_bricks=len(face),
                last_brick_xy=face[0] if len(face) == 1 else None,
                ball_bounds=ball,
                lives_after=new,
                before=previous["key"],
                after=current["key"],
            )
        )
    return dict(
        starting_lives=rows[0]["lives"],
        starting_bricks=len(rows[0]["bricks"]),
        final_lives=rows[-1]["lives"],
        final_bricks=len(rows[-1]["bricks"]),
        readable_lives=sum(r["lives"] is not None for r in rows),
        pictures=len(rows),
        life_decreases=decreases,
        resets=resets,
    )


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--draw"]:
        draw()
        sys.exit(0)
    labels = digits()
    print(
        json.dumps(
            {
                role: check_board(
                    contents(HERE / "games" / (role + "-a.tar.xz")), labels
                )
                for role in ("baseline", "trial", "short")
            },
            indent=2,
        )
    )
