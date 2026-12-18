"""Draw two actual maze pictures and the charge measured after each flower detour."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from detours import APRIL, HERE, read_picture, study, walking_distances


def font(size, bold=False):
    choices = (
        ("Arial Bold.ttf" if bold else "Arial.ttf"),
        ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    )
    for name in choices:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def nearest(board):
    ground = board.replace("f", ".")
    return min(
        (walking_distances(ground[:i] + "f" + ground[i + 1 :])["flower"], i)
        for i, tile in enumerate(board)
        if tile == "f"
    )[1]


def draw():
    result = Image.new("RGB", (1320, 720), "#f5f3ed")
    pen = ImageDraw.Draw(result)
    ink, muted = "#1c2a34", "#46545e"
    pen.text((46, 30), "What did the flower detour buy?", font=font(48, True), fill=ink)
    pen.text(
        (48, 96),
        "Same April maze and agent. Each flower added one nutrient.",
        font=font(25),
        fill=muted,
    )
    styles = (("Player", "#ffe275"), ("Flower", "#ff8492"), ("Stairs", "#8de1ef"))
    for ix, (case, folder) in enumerate(
        zip(study(), (HERE / "april-trial/pictures", APRIL / "route"))
    ):
        source = folder / (case["scene"] + ".jpg")
        board, _ = read_picture(source)
        x = 48 + 625 * ix
        pen.text(
            (x, 162),
            f"Floor {case['floor']}   ·   {case['frame'] / 20:.1f} s",
            font=font(25, True),
            fill=ink,
        )
        cells = [board.index("@"), nearest(board), board.index(">")]
        xy = [(c % 30 + 0.5, c // 30 + 0.5) for c in cells]
        cx = (min(i for i, j in xy) + max(i for i, j in xy)) / 2
        cy = (min(j for i, j in xy) + max(j for i, j in xy)) / 2
        with Image.open(source) as original:
            w, h = original.size
            size = min(w / 30, h / 22)
            left, top = (w - 30 * size) / 2, (h - 20 * size) / 2
            box = (
                left + (cx - 5.0) * size,
                top + (cy - 2.45) * size,
                left + (cx + 5.0) * size,
                top + (cy + 2.45) * size,
            )
            zoom = original.convert("RGB").resize(
                (596, 292), Image.Resampling.NEAREST, box=box
            )
        overlay = ImageDraw.Draw(zoom)
        for (i, j), (_, color) in zip(xy, styles):
            px, py = (i - cx + 5) * 59.6, (j - cy + 2.45) * 292 / 4.9
            overlay.rounded_rectangle(
                (px - 26, py - 26, px + 26, py + 26), radius=4, outline=color, width=3
            )
        result.paste(zoom, (x, 206))
        sign = "+" if case["difference"] >= 0 else "−"
        gain = f"{sign}{abs(case['difference'])} charge at the stairs"
        pen.text(
            (x, 521),
            gain,
            font=font(37, True),
            fill=("#216652" if ix == 0 else "#993d33"),
        )
        pen.text(
            (x, 578),
            f"{case['actual_steps']} turns via the flower. {case['stairs_distance']} steps straight to the exit.",
            font=font(22),
            fill=ink,
        )
        pen.text(
            (x, 616),
            f"Arrived with {case['charge_at_next_room']} charge. Direct walk would leave {case['charge_on_direct_walk']}.",
            font=font(22),
            fill=muted,
        )
    for i, (name, color) in enumerate(styles):
        x = 48 + i * 148
        pen.rounded_rectangle(
            (x, 677, x + 18, 695), radius=2, fill="#14263a", outline=color, width=3
        )
        pen.text((x + 27, 672), name, font=font(20), fill=ink)
    result.save(HERE / "flower-detours.png", optimize=True)


if __name__ == "__main__":
    draw()
