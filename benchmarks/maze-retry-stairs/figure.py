"""Draw the two actual pictures at the instant one notebook first reached floor four."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from live import HERE, compare, game


def font(size, bold=False):
    names = (
        ("DejaVuSans-Bold.ttf", "Arial Bold.ttf")
        if bold
        else ("DejaVuSans.ttf", "Arial.ttf")
    )
    for name in names:
        for p in (name, str(Path("/System/Library/Fonts/Supplemental") / name)):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def draw():
    paths = [HERE / "linux-selected", HERE / "linux-trial"]
    report = compare(*paths)
    pairs = report["matched"]
    assert (
        len(pairs) == 1
        and pairs[0]["same_arrival_board_and_hud"]
        and pairs[0]["saved_game_s"] >= 0.2
    )
    before, after = report["selected_crossings"][0], report["trial_crossings"][0]
    delta = after["arrival"] - after["start"]
    canvas = Image.new("RGB", (860, 443), "#13212a")
    layout = ImageDraw.Draw(canvas)
    layout.text(
        (25, 18),
        "The same two arrows to floor four",
        font=font(30, True),
        fill="#f9f2df",
    )
    layout.text(
        (25, 64),
        f"Both screens at {delta / 20:.1f} game seconds after the first arrow",
        font=font(19),
        fill="#bad1d4",
    )
    for i, (folder, cross, title) in enumerate(
        zip(paths, (before, after), ("Selected notebook", "Earlier stair input"))
    ):
        x = 25 + i * 420
        rows = {r["frame"]: r for r in game(folder)["turns"]}
        row = rows[cross["start"] + delta]
        file = folder / "pictures" / (row["image_sha256"] + ".jpg")
        with Image.open(file) as im:
            im = im.convert("RGB")
            im.thumbnail((388, 243), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, 139))
        color = "#efc773" if i == 0 else "#92dbcc"
        layout.text((x, 108), title, font=font(20, True), fill=color)
        layout.text(
            (x, 395),
            f"Floor {row['hud']['floor']} here    ·    Floor 4 at {cross['elapsed_game_s']:.1f} s",
            font=font(21, True),
            fill=color,
        )
    canvas.save(HERE / "same-stairs.png")


if __name__ == "__main__":
    draw()
