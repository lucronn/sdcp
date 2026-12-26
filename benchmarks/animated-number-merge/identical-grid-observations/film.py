"""Render the original camera and each player's measured grid-search events."""

from gzip import open as open_gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
PAPER, INK, MUTED = "#f7f4eb", "#1b282a", "#4b585b"
RED, GREEN = "#a13826", "#00664e"
SIZE = (1120, 670)


@lru_cache(maxsize=18)
def font(size, bold):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def label(draw, position, value, size, color=INK, bold=False):
    draw.text(position, value, font=font(size, bold), fill=color)


def receipt(path):
    with open_gzip(path, "rt") as stream:
        return json.load(stream)


def make_card(camera, packet, row):
    page = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(page)
    label(draw, (30, 15), "Does the player still search after it wins?", 41, bold=True)
    label(
        draw,
        (32, 78),
        "The original game picture and both players’ decisions on the same turn.",
        23,
        MUTED,
    )
    raw = (camera / "pictures" / (packet["image"] + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == packet["image"]
    with Image.open(BytesIO(raw)) as picture:
        picture = picture.crop((138, 54, 701, 811))
        picture.thumbnail((455, 475), Image.Resampling.LANCZOS)
        page.paste(picture, (42, 136))
    label(
        draw, (42, 622), f"Game clock   {packet['seconds']:.1f} seconds", 23, bold=True
    )
    for idx, role in enumerate(("previous", "trial")):
        y = 140 + idx * 174
        label(draw, (524, y), ("Previous player", "Revised player")[idx], 27, bold=True)
        action, total = row[role]
        color = (
            GREEN
            if action == "Reused the grid result"
            else (RED if action == "Searched for the grid" else MUTED)
        )
        label(draw, (524, y + 46), action, 31, color, True)
        label(draw, (525, y + 92), f"{total} full grid searches so far", 23, MUTED)
    response = (
        "Wait" if row["tool"] == "skip" else row["params"].get("key", row["tool"])
    )
    label(draw, (524, 546), f"Both chose   {response}", 26, bold=True)
    return page


def film(camera, panel, sections, movie, audit_out):
    captures = json.loads((camera / "pictures.json").read_bytes())
    ledgers = {
        role: receipt(panel / (role + ".json.gz")) for role in ("previous", "trial")
    }
    clock = json.loads(sections.read_bytes())
    assert clock["picture"] == captures[-1]["image"]
    entries = []
    totals = {"previous": 0, "trial": 0}
    for packet, previous, trial in zip(captures, *ledgers.values(), strict=True):
        assert previous[0] == trial[0] == packet["frame"] and previous[2:] == trial[2:]
        state = {"frame": packet["frame"], "tool": trial[2], "params": trial[3]}
        for role, record in (("previous", previous), ("trial", trial)):
            grids = [e for e in record[1] if e[0] == "grid"]
            assert len(grids) <= 1
            searched = bool(grids and grids[0][-1])
            totals[role] += searched
            status = "Used the current layout"
            if grids:
                status = (
                    "Searched for the grid" if searched else "Reused the grid result"
                )
            state[role] = (status, totals[role])
        entries.append(state)
    index = next(
        i for i, r in enumerate(captures) if r["frame"] == clock["first_still_frame"]
    )
    last_reads = {role: totals[role] - entries[index - 1][role][1] for role in totals}
    assert last_reads == {"previous": clock["victory_turns"], "trial": 1}
    movie.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        listing = []

        def add(page, duration):
            name = f"frame-{len(listing) // 2:03}.png"
            page.save(tmp / name)
            listing.extend([f"file '{name}'", f"duration {duration:.2f}"])

        for p, r in zip(captures, entries, strict=True):
            t = p["seconds"]
            if 13.4 <= t <= 20 or t in (36.0, 60.0, 89.8):
                duration = 1.4 if t in (13.4, 17.0, 36.0, 60.0, 89.8) else 0.2
                add(make_card(camera, p, r), duration)
        end = Image.new("RGB", SIZE, PAPER)
        draw = ImageDraw.Draw(end)
        label(draw, (32, 28), "The win screen stayed up for 73 seconds.", 42, bold=True)
        label(
            draw,
            (33, 99),
            "The organizer delivered the same picture 365 times.",
            26,
            MUTED,
        )
        label(draw, (32, 180), "Previous player", 28, bold=True)
        label(draw, (585, 180), "Revised player", 28, bold=True)
        for x, role in ((32, "previous"), (585, "trial")):
            scans = last_reads[role]
            label(
                draw,
                (x, 240),
                f"{scans} grid " + ("search" if scans == 1 else "searches"),
                41,
                GREEN if scans == 1 else RED,
                True,
            )
            ms = clock["medians"][role]["victory_ms"]
            label(draw, (x, 320), f"{ms / 1000:.2f} s of player CPU", 31, bold=True)
        label(
            draw,
            (32, 465),
            "All 449 decisions matched, including every wait after the win.",
            27,
            bold=True,
        )
        label(
            draw,
            (32, 529),
            "CPU shown covers the identical victory pictures only.",
            24,
            MUTED,
        )
        label(draw, (32, 575), "Median of six runs per player on Ubuntu.", 22, MUTED)
        add(end, 5)
        listing.append(listing[-2])
        (tmp / "frames.txt").write_text("\n".join(listing) + "\n")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                "frames.txt",
                "-vf",
                "fps=25,format=yuv420p",
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-threads",
                "2",
                "-movflags",
                "+faststart",
                str(movie),
            ],
            cwd=tmp,
            check=True,
        )
    audit_out.write_text(
        json.dumps(
            dict(
                sha256=sha256(movie.read_bytes()).hexdigest(),
                last_picture=clock["picture"],
                victory_searches=last_reads,
                turns=entries,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    film(*(Path(a).resolve() for a in sys.argv[1:]))
