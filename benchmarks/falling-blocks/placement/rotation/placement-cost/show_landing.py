"""Illustrate a computed landing table and its next reuse on actual organizer pictures."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from replay import HERE, KEYS, ROTATION, observations, players


def find():
    with players() as modules:
        m = modules["candidate"]
        p = m.BlockPlayer(KEYS)
        prev = None
        for obs, expected in observations(ROTATION / "fresh-rotation.tar.xz"):
            before = m.clear_landing_scores.cache_info()
            assert p.decide(obs) == expected
            after = m.clear_landing_scores.cache_info()
            if after == before or not p.pile or len(p.pile) < 8:
                prev = None
                continue
            piece = p.previous_cells - p.pile
            shape = m.normalize(piece)
            current = dict(
                frame=obs.frame,
                seconds=obs.elapsed_s,
                image=obs.image,
                shape=shape,
                pile=frozenset(p.pile),
                column=min(x for x, _ in piece),
                top=min(y for _, y in piece),
                hit=after.hits > before.hits,
                edges=tuple(map(int, p.grid.edges)),
                key=expected[1].get("key"),
            )
            if (
                prev
                and not prev["hit"]
                and current["hit"]
                and current["frame"] == prev["frame"] + 4
                and prev["shape"] == current["shape"]
                and prev["pile"] == current["pile"]
                and (prev["column"], prev["top"]) != (current["column"], current["top"])
            ):
                options = m.clear_landing_scores(
                    shape, current["pile"], len(p.grid.xs), len(p.grid.ys)
                )
                return prev, current, len(options)
            prev = current
    raise ValueError("No adjacent pictured calculation and reuse")


def font(size, bold=False):
    choices = (
        ["DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
        if bold
        else ["DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
    )
    for path in choices:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def main():
    first, second, n = find()
    image = Image.new("RGB", (816, 560), "#15202a")
    pen = ImageDraw.Draw(image)
    pen.text(
        (28, 22),
        "The piece moved. The pile stayed put.",
        font=font(29, True),
        fill="white",
    )
    pen.text(
        (29, 67),
        "Two consecutive observations from the falling-block game",
        font=font(17),
        fill="#c9d9e7",
    )
    rows = []
    for x, turn, caption in (
        (30, first, f"Scored {n} landings"),
        (421, second, f"Reused the same {n} scores"),
    ):
        left, top, right, bottom = turn["edges"]
        with Image.open(BytesIO(turn["image"])) as source:
            board = source.crop((left - 3, top - 3, right + 4, bottom + 4))
        board.thumbnail((254, 341), Image.Resampling.LANCZOS)
        image.paste(board, (x + (360 - board.width) // 2, 131))
        pen.text(
            (x, 100),
            f"{turn['seconds']:.1f} game seconds",
            font=font(17),
            fill="#d8e4ed",
        )
        pen.text((x, 484), caption, font=font(22, True), fill="#9bdcc7")
        pen.text(
            (x, 520), f"Issued {turn['key'] or 'skip'}", font=font(17), fill="white"
        )
        rows.append(
            dict(
                frame=turn["frame"],
                seconds=turn["seconds"],
                picture=sha256(turn["image"]).hexdigest(),
                column=turn["column"],
                top=turn["top"],
                cache_hit=turn["hit"],
                key=turn["key"],
            )
        )
    image.save(HERE / "same-pile.png")
    print(
        json.dumps(
            dict(landings=n, pile_cells=len(first["pile"]), turns=rows), indent=2
        )
    )


if __name__ == "__main__":
    main()
