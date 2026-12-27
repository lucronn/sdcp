"""Cut the repeated picture and the two descents from the board L recordings."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw
from measure_drop import comparison, recording
from visibility import acknowledged, same_color

HERE = Path(__file__).resolve().parent
LANDING = HERE.parent / "landing-frame"
sys.path.insert(0, str(LANDING))
style = spec_from_file_location("landing_film", LANDING / "film.py")
art = module_from_spec(style)
style.loader.exec_module(art)

text, stamp = art.text, art.stamp
PLAYERS = (("Selected", "Down once", art.GOLD), ("Trial", "Release, then Down twice", art.MINT))


def top(cells):
    """One-based top row of the red piece on the left wall, or no reliable reading."""
    red = {p for p, color in cells.items() if same_color([color, (255, 0, 0)])}
    if len(red) == 4:
        row = min(r for r, _ in red)
        if red == {(row, 0), (row, 1), (row + 1, 1), (row + 1, 2)}:
            return row + 1


def measure(camera, event):
    assert camera.seed == 3427224514
    assert acknowledged(camera.turns[14], camera.turns[15])
    rows = {t: top(camera.board_at(t)) for t in range(48, 65)}
    assert rows[48] == rows[52] == 8 and rows[53] == rows[56] == 9
    steps = None
    if event["through"] == 64 and all(delta == 1 for _, delta in event["changes"]):
        steps = [tick for tick, _ in event["changes"]]
    entry = None
    for t in range(65, 161):
        if camera.timeline[t] == camera.timeline[t - 1]:
            continue
        cells = camera.board_at(t)
        if top(cells) == 19 and any(row == 0 for row, _ in cells):
            entry = t
            break
    return dict(top_rows=rows, step_frames=steps, next_entry=entry)


def page(label, title=None):
    image = Image.new("RGB", art.SIZE, art.INK)
    draw = ImageDraw.Draw(image)
    text(draw, 48, 43, "SDCP    /    FALLING BLOCKS    /    PRACTICE BOARD L", 23, art.MINT)
    text(draw, 1392, 43, label, 23, art.MUTED, "rm")
    draw.line((48, 78, 1392, 78), art.RULE, 2)
    if title:
        text(draw, 46, 148, title, 54)
    return image, draw


def detail(image, draw, camera, result, tick, x, left, right, color):
    text(draw, x, 240, left, 31, color)
    text(draw, x + 660, 240, right, 29, art.WHITE, "rm")
    art.court(image, camera, tick, x, 284, 6, 8, 48)
    row = result["top_rows"][tick]
    if row is not None:
        y = 284 + (row - 7) * 48
        draw.line((x + 102, y, x + 494, y), color, 3)
        text(draw, x + 507, y, f"Row {row}", 37, color)


def opening(camera, result):
    for first, last, title, note in (
        (48, 52, "The game accepted Down.",
         "The next four pictures match frame 48. Both players wait at frame 52."),
        (52, 53, "One picture later, the piece drops a row.",
         "All four pictures from frame 53 through frame 56 show this lower position."),
    ):
        image, draw = page(f"{(last - first) * 50} ms APART", title)
        for tick, x in ((first, 48), (last, 732)):
            action = {48: "Press Down", 52: "Wait", 53: "First movement"}[tick]
            detail(image, draw, camera, result, tick, x, stamp(tick), action, art.MUTED)
        text(draw, 48, 737, note, 34, bold=False)
        yield image, 72


def steps_label(result, tick):
    steps = result["step_frames"]
    if steps is None:
        return "Unclear"
    count = sum(t <= tick for t in steps)
    return f"{count} step" if count == 1 else f"{count} steps"


def drops(cameras, results, shared):
    for tick in range(56, 65):
        if tick < 60:
            title = "The players make different requests."
            note = "The trial checks that the piece moved one row before it requests two taps."
        elif tick == 60:
            title = "The pictures still match." if shared else "The pictures at frame 60"
            note = "The game draws frame 60 before the new key presses take effect. Count from here."
        else:
            title = "Single-row steps since frame 60"
        image, draw = page(stamp(tick), title)
        for camera, result, player, x in zip(cameras, results, PLAYERS, (48, 732)):
            name, action, color = player
            detail(image, draw, camera, result, tick, x, name, action + " at frame 56", color)
            if tick > 60:
                text(draw, x, 733, steps_label(result, tick), 39, color)
                for i, t in enumerate(range(61, 65)):
                    edge = x + 206 + i * 113
                    reached = t <= tick
                    moved = reached and t in (result["step_frames"] or [])
                    draw.line((edge, 764, edge + 92, 764), color if moved else art.RULE, 5)
                    text(draw, edge + 46, 725, str(t), 30, art.WHITE if reached else art.RULE, "mm")
        if tick <= 60:
            text(draw, 48, 737, note, 32, bold=False)
        yield image, {56: 70, 60: 52, 64: 64}.get(tick, 6 if tick < 60 else 19)


def descent(cameras, results):
    """Keep both cameras on the same clock through the next entry."""
    last = max(r["next_entry"] or 96 for r in results)
    for index in range(1, 97):
        tick = 64 + (last - 64) * index // 96
        image, draw = page("SAME CLOCK    /    " + stamp(tick))
        for camera, result, player, x, side in zip(cameras, results, PLAYERS, (378, 742), (48, 1102)):
            name, _, color = player
            art.court(image, camera, tick, x, 124, 0, 20, 32)
            text(draw, side, 179, name, 38, color)
            text(draw, side, 307, "Frames 61 to 64", 28, art.MUTED)
            text(draw, side, 374, steps_label(result, 64), 55, color)
            entry = result["next_entry"]
            if entry and tick >= entry:
                text(draw, side, 568, "Next piece", 30, art.MUTED)
                text(draw, side, 632, f"Frame {entry}", 43)
                text(draw, side, 691, f"{entry / art.FPS:.2f} s", 34, color)
        yield image, 60 if index == 96 else 1


def render(path):
    sources = [HERE / f"l-{role}.tar.xz" for role in ("selected", "trial")]
    cameras = [recording(source) for source in sources]
    report = comparison(*cameras, 56)
    assert report["identical_pictures_through"] >= 56
    shared = report["identical_pictures_through"] == 60
    results = [measure(camera, report[role]) for camera, role in zip(cameras, ("selected", "trial"))]
    scenes = (opening(cameras[0], results[0]), drops(cameras, results, shared), descent(cameras, results))
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        output = Path(folder) / path.name
        count = art.encode(output, scenes)
        output.replace(path)
    print(json.dumps(dict(
        file=path.name, sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
        width=art.SIZE[0], height=art.SIZE[1], fps=art.FPS, frames=count, duration_s=count / art.FPS,
        codec="h264", sources={p.name: sha256(p.read_bytes()).hexdigest() for p in sources},
        decision=56, shared_through_60=shared, both_taps_seen=report["both_taps_seen"],
        selected=results[0], trial=results[1],
    ), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    if not __debug__:
        cli.error("Enable assertions to verify the pictures and controls.")
    render(cli.parse_args().path)
