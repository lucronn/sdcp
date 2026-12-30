"""Show the wording that changed both complete familiar replays and how many other lines failed."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageDraw, ImageFont


def load(path):
    return json.loads(path.read_bytes())


def render(bench, study, output):
    snapshots = []
    matched = []
    for player in ("parent", "candidate"):
        report = load(study / f"replay-{player}.json")
        assert report["deck"] == sha256((study / "deck.json").read_bytes()).hexdigest()
        matched.append(set(report["matched_both"]))
        snapshots.append(report["games"])
    changed, = matched[1] - matched[0]
    author, index = map(int, changed.split("."))
    wording = load(study / "deck.json")[author-1]["eligible"][index-1]
    first, second = wording.split(". ", 1)
    camera_path = bench / "round-entry/one-less-tap/figure.py"
    sys.path.insert(0, str(camera_path.parent))
    camera = run_path(str(camera_path))["camera"]
    frames = {}
    canvas = Image.new("RGB", (1440, 850), "#F7F5EF")
    ink, muted, accent, previous = "#152D30", "#496363", "#006C60", "#914825"
    pen = ImageDraw.Draw(canvas)
    fonts = bench.parent / "site/fonts"

    def label(x, y, words, size, bold=False, color=ink, width=1330):
        font = ImageFont.truetype(str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)
        assert font.getlength(words) <= width and x + font.getlength(words) <= 1400, words
        pen.text((x, y), words, font=font, fill=color, anchor="lt")

    label(50, 40, "One more way to say “play again”", 54, True)
    label(53, 125, "“" + first + ".", 34)
    label(53, 174, second + "”", 34)
    for i, game in enumerate(("divarr", "parking")):
        folder = bench / "round-entry/restart-phrases/transfer/games" / game
        rec = load(folder / "result.json")
        prior, trial = (s[game]["replies"][changed] for s in snapshots)
        assert prior["first_difference"] == dict(frame=4, recorded_ms=100, proposed_ms=0)
        assert trial["matched"] == 299 and trial["first_difference"] is None
        assert all(s[game]["archive"] == rec["archive"]["sha256"] for s in snapshots)
        timeline, images = camera(folder, "usual", rec["archive"], rec["players"]["usual"], (4,))
        key = timeline[3]
        frames[game] = key
        x = 52 + 314*i
        label(x, 254, game.upper(), 24, True)
        view = images[key].crop((130, 10, 510, 390)).resize((290, 290), Image.Resampling.LANCZOS)
        canvas.paste(view, (x, 296))
    label(52, 609, "Original opening pictures at 0.2 seconds", 23, color=muted)
    for i, (version, color) in enumerate(((35, previous), (37, accent))):
        y = 254 + i*199
        label(734, y, f"Revision {version}", 28, True, color)
        label(734, y+49, ("Skipped the first move", "Pressed Space for 100 ms")[i], 40, True)
        label(734, y+110, ("Both replays stopped at the first difference.",
                            "Matched all 299 moves in each recording.")[i], 25, color=muted)
    pen.line((52, 669, 1388, 669), fill="#B9C8C3", width=2)
    label(52, 698, "New wordings that matched both full recordings", 28, True)
    for i, (version, color) in enumerate(((35, previous), (37, accent))):
        x = 52 + 690*i
        label(x, 770, f"R{version}   {len(matched[i])}/16", 27, True, color)
        for j in range(16):
            code = f"{j//8+1}.{j%8+1}"
            left = x + 170 + 28*j
            pen.rounded_rectangle((left, 767, left+22, 797), radius=3,
                                  fill=color if code in matched[i] else "#D4DEDA")
    canvas.save(output)
    return dict(wording=wording, key=changed, frame=4, original_jpegs=frames,
                complete_matches=list(map(len, matched)), png=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "study", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    print(json.dumps(render(args.benchmarks, args.study, args.output), indent=2))
