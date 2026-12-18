"""Make the progress figure with a game JPEG from an original serialized request."""

from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        name = "Arial Bold.ttf" if bold else "Arial.ttf"
        return ImageFont.truetype(name, size)


def draw(kit):
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.serialization import (
        deserialize,
        kaggle_evaluation_proto as proto,
    )

    result = json.loads((HERE / "results.json").read_bytes())
    cases = result["sample_cpu"]["linux"]
    with tarfile.open(HERE / "linux-new.wires.tar.gz") as archive:
        files = [m for m in archive.getmembers() if m.name.startswith("blarglike/")]
        item = max(files, key=lambda m: int(Path(m.name).stem))
        message = proto.KaggleEvaluationRequest.FromString(
            archive.extractfile(item).read()
        )
    obs = deserialize(message.args[0])["observation"]
    board = Image.open(BytesIO(obs["image"])).convert("RGB")
    canvas = Image.new("RGB", (1150, 605), "#f4f1e9")
    d = ImageDraw.Draw(canvas)
    ink = "#182c31"

    def label(x, y, text, size=20, bold=False, fill=ink):
        d.text((x, y), text, fill=fill, font=font(size, bold))

    label(34, 24, "The same game pictures, faster to pack", 40, True)
    label(35, 85, "Time spent building a move request on the Linux VM", 23)
    d.rounded_rectangle((34, 144, 534, 466), radius=10, fill="#182124")
    board = ImageOps.contain(board, (494, 316))
    canvas.paste(
        board, (34 + (500 - board.width) // 2, 144 + (322 - board.height) // 2)
    )
    label(35, 479, f"Maze picture from game frame {obs['frame']}", 18, True)
    d.rectangle((573, 145, 592, 161), fill="#9aa8aa")
    label(601, 139, "Previous", 17)
    d.rectangle((710, 145, 729, 161), fill="#147c67")
    label(737, 139, "Direct picture writes", 17)
    order = [
        ("off_line", "Off Line"),
        ("blarglike", "Blarglike"),
        ("cavebots", "CaveBots"),
        ("asteroid_capitalist", "Asteroid Capitalist"),
    ]
    maximum = max(cases[k][mode + "_ms"] for k, _ in order for mode in ("old", "new"))
    for index, (key, name) in enumerate(order):
        y = 185 + index * 83
        label(573, y, name, 19, True)
        for i, (mode, color) in enumerate([("old", "#9aa8aa"), ("new", "#147c67")]):
            value = cases[key][mode + "_ms"]
            top = y + 30 + i * 17
            end = 573 + max(1, round(388 * value / maximum))
            d.rectangle((573, top, end, top + 10), fill=color)
            label(end + 9, top - 6, f"{value:.2f} ms", 14)
    d.line((34, 539, 1115, 539), fill="#bbc4bf")
    label(
        35,
        555,
        "Median CPU across nine replays of the saved requests. Both builders matched the original bytes.",
        19,
    )
    canvas.save(HERE / "picture-preparation.png")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
