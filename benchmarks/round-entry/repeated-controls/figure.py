"""Draw a scorecard from the two evidence archives for each matched pair."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont


def snapshot(folder, role, arm, tick):
    report = folder / f"{role}.json"
    assert sha256(report.read_bytes()).hexdigest() == arm["report"]
    card = json.loads(report.read_bytes())
    assert card["recorded"]["scores"]["60"]["points"] == arm["points"]["60"]
    path = folder / f"{role}.tar.xz"
    assert sha256(path.read_bytes()).hexdigest() == card["archive"]["sha256"]
    with tarfile.open(path) as stream:
        metadata = stream.extractfile(role + "/pictures.json").read()
        assert sha256(metadata).hexdigest() == card["recorded"]["evidence"]["pictures.json"]
        frames = [key for row in json.loads(metadata) for _, key in row["recent"]]
        assert len(frames) == 1196 and 1 <= tick <= len(frames)
        key = frames[tick - 1]
        data = stream.extractfile("pictures/" + key + ".jpg").read()
        assert sha256(data).hexdigest() == key
    return frames, data


def render(bench, root, output):
    summary = json.loads((root / "summary.json").read_bytes())
    decision = json.loads((root / "outcome.json").read_bytes())
    assert sha256((root / "summary.json").read_bytes()).hexdigest() == decision["summary"]
    counts = decision["positives"]
    fonts = bench.parent / "site/fonts"
    canvas = Image.new("RGB", (1440, 1290), "#111d29")
    draw = ImageDraw.Draw(canvas)
    ink, muted, mint, gold = "#f5f8fa", "#bccbda", "#73e4bf", "#ffd09a"

    def label(x, y, text, size, color=ink, bold=False, width=1330):
        path = fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")
        font = ImageFont.truetype(str(path), size)
        assert font.getlength(text) <= width and x + font.getlength(text) < 1400, text
        draw.text((x, y), text, font=font, fill=color, anchor="lt")

    label(58, 44, "SDCP     /     REVISION 50  vs  55     /     ONE MINUTE PER GAME", 23, muted, True)
    label(54, 95, "Which games did it actually start?", 62, bold=True)
    label(58, 185, f"New instructions understood     {counts['parent']}/30  →  {counts['candidate']}/30", 34, mint, True)
    for i, (name, game) in enumerate(summary["games"].items()):
        x, y = 56 + 448 * (i % 3), 262 + 475 * (i // 3)
        folder = root / "episodes" / name
        parent, candidate = game["live"]["parent"], game["live"]["candidate"]
        assert parent["points"] == candidate["points"]
        assert parent["first_action"] == candidate["first_action"]
        pts = parent["points"]["60"]
        tick = 600
        first, data = snapshot(folder, "parent", parent, tick)
        second, other = snapshot(folder, "candidate", candidate, tick)
        assert first == second and data == other
        image = Image.open(BytesIO(data)).convert("RGB")
        assert image.size == (640, 400)
        playing = parent["first_action"] is not None
        label(x, y, name.upper(), 29, ink, True, 202)
        label(x + 206, y + 3, "Started" if playing else "Title screen", 24, mint if playing else gold, True, 200)
        canvas.paste(image.crop((120, 0, 520, 400)).resize((360, 360), Image.Resampling.NEAREST), (x + 32, y + 46))
        label(x + 33, y + 420, f"R50    {pts} pts", 24, muted, True, 175)
        label(x + 234, y + 420, f"R55    {pts} pts", 24, muted, True, 175)
    label(58, 1231, "Both versions showed the same frames. Pictures at 30 seconds, scores at 60.", 26, muted)
    with output.open("xb") as stream:
        canvas.save(stream, format="PNG")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "study", "output"):
        cli.add_argument(name, type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    render(args.benchmarks, args.study, args.output)
