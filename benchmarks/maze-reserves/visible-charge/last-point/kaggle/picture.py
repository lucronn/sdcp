"""Show two verified original camera crops from the rehearsal of the Kaggle download."""

from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw

from verify import HERE, frame_at, ledger, read


def picture(folder, measurement, destination):
    art = run_path(str(HERE.parents[1] / "film.py"))
    fork = measurement["fork"]
    if not measurement["accepted_pickup"]:
        raise ValueError("A confirmed pickup is required")
    rows = ledger(folder)
    canvas = Image.new("RGB", (1186, 484), "#101923")
    draw = ImageDraw.Draw(canvas)
    for index, (frame, digest, label) in enumerate((
        (fork["frame"], fork["jpeg"], "Right arrow issued"),
        (fork["landing_frame"], fork["landing_jpeg"], "Battery collected"),
    )):
        row, jpeg = frame_at(folder / "decisions.zst", rows, frame)
        if row["image_sha256"] != digest:
            raise ValueError("Wrong camera picture for the measured event")
        cells = row.get("maze_tiles") or row["maze_scene"]["cells"]
        x = 20 + index * 592
        draw.text((x, 12), f"{row['seconds']:.1f} s    {label}", font=art["font"](29, True), fill="#EAF3FF")
        board = art["tile_view"](jpeg, cells, fork["origin"], fork["target"])
        canvas.paste(board, (x, 66))
        with Image.open(BytesIO(jpeg)) as source:
            if source.size != (1600, 1000):
                raise ValueError("Unexpected organizer camera layout")
            hud = source.crop((76, 0, 651, 35)).resize((555, 34), Image.Resampling.LANCZOS)
        canvas.paste(hud, (x, 424))
    canvas.save(destination, "PNG", optimize=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("maze", type=Path)
    cli.add_argument("measurement", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    picture(args.maze, read(args.measurement)["maze"], args.output)
