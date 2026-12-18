"""Replay both measured crossings at game speed using tile art from their shared opening picture."""

from hashlib import sha256
from io import BytesIO

from PIL import Image, ImageDraw

from draw import font, read
from score import HERE, PREVIOUS, observed_crossing, pickups, read_day

STUDY = HERE / "both"
TILE = 26
INK = "#182e35"
PAPER = "#f6f5ef"


def replay():
    reports = read_day("april", STUDY / "april")
    fork = reports["redirects"][0]
    peer = fork["selected_at_same_visit"]
    origins = [peer["parent_frame"], fork["frame"]]
    streams = [read(PREVIOUS / "april-control-repeat"), read(STUDY / "april")]
    tracks = [observed_crossing(rows, f) for rows, f in zip(streams, origins)]
    rooms = [t[0]["maze_tiles"] for t in tracks]
    assert rooms[0] == rooms[1] and all(
        t[0]["image_sha256"] == fork["picture"] for t in tracks
    )
    raw = (STUDY / "april/pictures" / (fork["picture"] + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == fork["picture"]
    art = Image.open(BytesIO(raw)).convert("RGB")
    cell = min(art.width / 30, art.height / 22)
    left = (art.width - 30 * cell) / 2
    top = (art.height - 20 * cell) / 2

    def sprite(i):
        x = left + (i % 30) * cell
        y = top + (i // 30) * cell
        return art.resize(
            (TILE, TILE), Image.Resampling.LANCZOS, box=(x, y, x + cell, y + cell)
        )

    source = rooms[0]
    original = [sprite(i) for i in range(600)]
    sprites = {kind: original[source.index(kind)] for kind in set(source)}
    stairs = source.index(">")
    positions = [r["maze_tiles"].index("@") for t in tracks for r in t[:-1]]
    xs = [i % 30 for i in positions + [stairs]]
    ys = [i // 30 for i in positions + [stairs]]
    x0, x1 = max(0, min(xs) - 2), min(30, max(xs) + 3)
    y0, y1 = max(0, min(ys) - 1), min(20, max(ys) + 2)
    width, height = (x1 - x0) * TILE, (y1 - y0) * TILE
    span = max(width, 336)
    starts = [20, 40 + span]
    hits = [[h["frame"] for h in pickups(t[:-1], fork["targets"])] for t in tracks]
    assert all(len(h) == 2 for h in hits)
    frames = []
    for tick in range(max(map(len, tracks))):
        page = Image.new("RGB", (60 + 2 * span, 165 + height), PAPER)
        draw = ImageDraw.Draw(page)
        draw.text((20, 10), "The same two batteries", font=font(27, True), fill=INK)
        draw.text(
            (page.width - 20, 15),
            f"{tick / 5:.1f} s",
            anchor="ra",
            font=font(21, True),
            fill="#33666a",
        )
        draw.text(
            (20, 48),
            "Game-speed replay from the pictured tiles and counters",
            font=font(16),
            fill="#405965",
        )
        for x, title, track, collected in zip(
            starts, ("Selected agent", "Corrected trial"), tracks, hits
        ):
            off = min(tick, len(track) - 1)
            arrived = off == len(track) - 1
            row = track[off]
            floor = row["maze_tiles"]
            p = floor.index("@")
            left_x, top_y = x0, y0
            if arrived:
                left_x = max(0, min(30 - (x1 - x0), p % 30 - (x1 - x0) // 2))
                top_y = max(0, min(20 - (y1 - y0), p // 30 - (y1 - y0) // 2))
            assert row["frame"] - track[0]["frame"] == off * 4
            assert (row["fps"], row["grid_frames"]) == (20, 4)
            assert round((row["seconds"] - track[0]["seconds"]) * 1000) == off * 200
            draw.text((x, 77), title, font=font(19, True), fill=INK)
            scene = Image.new("RGB", (width, height))
            for yy in range(y1 - y0):
                for xx in range(x1 - x0):
                    i = (yy + top_y) * 30 + xx + left_x
                    kind = floor[i]
                    tile = original[i] if kind == source[i] else sprites[kind]
                    scene.paste(tile, (xx * TILE, yy * TILE))
            mark = ImageDraw.Draw(scene)
            for target in () if arrived else fork["targets"]:
                if floor[target] == "b":
                    a, b = (target % 30 - x0) * TILE, (target // 30 - y0) * TILE
                    mark.rectangle(
                        (a + 1, b + 1, a + TILE - 2, b + TILE - 2),
                        outline="#f1d384",
                        width=2,
                    )
            a, b = (p % 30 - left_x) * TILE, (p // 30 - top_y) * TILE
            mark.ellipse((a, b, a + TILE - 1, b + TILE - 1), outline="#71fff0", width=2)
            page.paste(scene, (x, 106))
            h = row["hud"]
            state = (
                f"Floor {h['floor']} at {off / 5:.1f} s"
                if arrived
                else f"{sum(f <= row['frame'] for f in collected)} of 2 batteries"
            )
            draw.text((x, 114 + height), state, font=font(19, True), fill=INK)
            draw.text(
                (x, 140 + height),
                f"{h['battery']} charge · {h['nutrients']} nutrients",
                font=font(16),
                fill="#405965",
            )
        if not frames:
            colors = page.quantize(colors=192)
        frames.append(page.quantize(palette=colors, dither=Image.Dither.NONE))
    durations = [200] * len(frames)
    durations[-1] = 1800
    out = STUDY / "route-replay.gif"
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=1,
    )
    with Image.open(out) as encoded:
        assert encoded.n_frames == len(durations)
        for n, duration in enumerate(durations):
            encoded.seek(n)
            assert encoded.info["duration"] == duration
    print(len(frames), "observations through", (len(frames) - 1) / 5, "game seconds")


if __name__ == "__main__":
    replay()
