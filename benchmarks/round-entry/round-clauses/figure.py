"""Show the PARKING score and title at the same frame in two verified recordings."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(archive, role, report, tick):
    assert digest(archive) == report["archive"]["sha256"]
    with tarfile.open(archive) as stream:
        data = stream.extractfile(role + "/pictures.json").read()
        frames = [key for row in json.loads(data) for _, key in row["recent"]]
        assert len(frames) == 1196 and 0 < tick <= len(frames)
        key = frames[tick - 1]
        pixels = stream.extractfile("pictures/" + key + ".jpg").read()
        assert sha256(pixels).hexdigest() == key
        image = Image.open(BytesIO(pixels)).convert("RGB")
        assert image.size == (640, 400)
        return frames, image.crop((120, 0, 520, 400))


def render(bench, folder, output):
    old = bench / "round-entry/restart-phrases/transfer/games/parking"
    local = folder / "episodes/parking"
    original = json.loads((old / "result.json").read_bytes())
    live = json.loads((local / "candidate.json").read_bytes())
    registration = json.loads((folder / "registration.json").read_bytes())
    baseline = json.loads((folder / "baseline.json").read_bytes())
    assert digest(folder / "registration.json") == baseline["registration"] == live["registration"]
    assert baseline["notebook"] == live["notebook"] and live["replay"]["matching"] == 299
    replies = baseline["games"]["parking"]["replies"]
    assert replies["direct"]["matched"] == 299 and replies["drawn"]["matched"] == 0
    assert live["recorded"]["calls"] == {"skip": 299}
    assert live["recorded"]["scores"]["60"]["points"] == 0
    score = original["players"]["usual"]["scores"]["60"]
    assert score["points"] == replies["direct"]["supported_archived_scores"]["60"] == 30
    tick = score["frame"]
    a, left = snapshot(old / "pictures.tar.xz", "usual", original, tick)
    b, right = snapshot(local / "candidate.tar.xz", "candidate", live, tick)
    assert a[:8] == b[:8] and len(set(b)) == 1
    case = registration["games"]["parking"]
    direct, legend = case["usual_controls"].split("\n", 1)
    drawn, same = case["registry"]["controls"].split("\n", 1)
    assert legend == same
    prefix = "Space is the only button. "
    assert all(line.startswith(prefix) for line in (direct, drawn))

    canvas = Image.new("RGB", (1280, 1030), "#101e2b")
    pen = ImageDraw.Draw(canvas)
    fonts = bench.parent / "site/fonts"
    ink, muted = "#f4f7fa", "#c4d1de"

    def label(x, y, text, size, color=ink, strong=False, width=1172):
        font = ImageFont.truetype(str(fonts / ("dm-sans-bold.ttf" if strong else "dm-sans.ttf")), size)
        assert font.getlength(text) <= width and x + font.getlength(text) <= 1230, text
        pen.text((x, y), text, font=font, fill=color, anchor="lt")

    label(52, 34, f"SDCP 51     /     PARKING     /     {tick / 20:.2f} SECONDS", 22, muted, True)
    label(50, 84, "Same game. Two ways to say “play again”.", 53, strong=True)
    for x, title, line, shot, result, color in (
            (52, "Original instructions", direct, left, "30 points", "#5adfbc"),
            (662, "New instructions", drawn, right, "0 points", "#ffbc79")):
        label(x, 176, title, 27, color, True, 564)
        words = ("“" + line.removeprefix(prefix) + "”").split()
        font = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 27)
        lines = [""]
        for word in words:
            candidate = (lines[-1] + " " + word).strip()
            if font.getlength(candidate) > 556:
                lines.append(word)
            else:
                lines[-1] = candidate
        assert len(lines) <= 3
        for index, value in enumerate(lines):
            label(x, 224 + index * 34, value, 27, width=562)
        canvas.paste(shot.resize((542, 542), Image.Resampling.NEAREST), (x, 332))
        label(x, 900, result, 40, color, True, 558)
    label(52, 969, "Matched all 299 moves in an earlier run.", 24, muted, width=560)
    label(662, 969, "Skipped all 299 turns in live practice.", 24, muted, width=560)
    assert not output.exists()
    canvas.save(output)
    print("Frame", tick, a[tick-1], b[tick-1])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "study", "output"):
        cli.add_argument(key, type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args = cli.parse_args()
    render(args.benchmarks, args.study, args.output)
