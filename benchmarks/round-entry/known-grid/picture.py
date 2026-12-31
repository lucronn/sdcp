"""Show the clear and the first changed reply on the same recorded draw."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from PIL import Image, ImageDraw, ImageFont


INK = "#121c29"
WHITE = "#f5f7fb"
DIM = "#aec3d4"
GOLD = "#ffd051"
CYAN = "#91e5db"


def pictures(root, role, digest, frames):
    path = root / "clear4/episodes/forfour" / f"{role}.tar.xz"
    assert sha256(path.read_bytes()).hexdigest() == digest
    with tarfile.open(path) as archive:
        index = json.load(archive.extractfile(f"{role}/pictures.json"))
        result = {}
        for frame in frames:
            key, = [item["image"] for item in index if item["frame"] == frame]
            jpeg = archive.extractfile(f"pictures/{key}.jpg").read()
            assert sha256(jpeg).hexdigest() == key
            result[frame] = jpeg
        return result


def render(args):
    root = args.evidence
    trial = json.loads((root / "outcome.json").read_bytes())["pairs"]["clear4"]
    summary = (root / "clear4/summary.json").read_bytes()
    assert sha256(summary).hexdigest() == trial["summary"]
    game = json.loads(summary)["games"]["forfour"]
    trace = json.loads((root / "after.json").read_bytes())["boards"]["fresh4"]
    frame = trace["first"]["frame"]
    clear = trace["recovery"]["frame"]
    final = 1112
    frames = [clear, frame, final]
    parent, candidate = [pictures(root, role, game["live"][role]["archive"]["sha256"], frames)
                         for role in ("parent", "candidate")]
    assert parent[clear] == candidate[clear] and parent[frame] == candidate[frame]
    assert sha256(parent[clear]).hexdigest() == trace["recovery"]["jpeg"]
    assert sha256(parent[frame]).hexdigest() == trace["first"]["jpeg"]
    assert game["comparison"]["first_difference"] == frame
    assert (clear, frame, trace["recovery"]["pieces"]) == (112, 160, 3)
    assert trace["first"]["previous"][0] == "press_key" and trace["first"]["current"][0] == "skip"
    assert game["comparison"]["left_action"] == trace["first"]["previous"]
    assert game["comparison"]["right_action"] == trace["first"]["current"]
    canvas = Image.new("RGB", (1500, 922), INK)
    draw = ImageDraw.Draw(canvas)
    fonts = args.benchmarks.parent / "site/fonts"

    def label(x, y, value, size, color=WHITE, *, bold=True):
        face = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
        font = ImageFont.truetype(str(fonts / face), size)
        assert x + font.getlength(value) <= canvas.width - 32
        draw.text((x, y), value, fill=color, font=font, anchor="lt")

    label(48, 44, "SDCP    /    FORFOUR     •     ONE MINUTE ON THE SAME BOARD", 23, CYAN)
    label(46, 91, "135 presses earned 1 point. 21 earned 10.", 54)
    panels = [
        ("Both players", frame, parent[frame], WHITE),
        ("Revision 66", final, parent[final], GOLD),
        ("Revision 68", final, candidate[final], CYAN),
    ]
    images = []
    for i, (title, number, jpeg, color) in enumerate(panels):
        x = 48 + i * 474
        photo = Image.open(BytesIO(jpeg)).convert("RGB")
        crop = photo.crop((130, 10, 510, 390)).resize((456, 456), Image.Resampling.NEAREST)
        canvas.paste(crop, (x, 242))
        label(x, 190, title, 30, color)
        label(x + 345, 194, f"{number / 20:.1f} s", 26, DIM)
        images.append(dict(title=title, frame=number, jpeg=sha256(jpeg).hexdigest()))
    label(48, 751, "Three pieces left", 32)
    label(48, 807, "The first different move", 28, DIM, bold=False)
    for i, (role, action, color) in enumerate((("parent", "Tapped", GOLD), ("candidate", "Waited", CYAN))):
        points = trial["scores"][role]["60"]
        presses = trial["presses"][role]
        assert (points, presses) == ((1, 135), (10, 21))[i]
        x = 522 + i * 474
        label(x, 751, f"{action} at 8 seconds", 32, color)
        unit = "point" if points == 1 else "points"
        label(x, 807, f"{presses} presses, {points} {unit} at 60 s", 28, DIM, bold=False)
    canvas.save(args.output, format="PNG")
    return dict(source="clear4", images=images,
                sha256=sha256(args.output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "evidence", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(render(cli.parse_args()), indent=2))
