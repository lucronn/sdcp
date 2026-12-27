"""Compare the two recorded AJ games at matching clears and on one game clock."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw
from score_pairs import ROLES, digest, read, recording, totals

HERE = Path(__file__).resolve().parent
LANDING = HERE.parents[1] / "landing-frame"
sys.path.insert(0, str(LANDING))
style = spec_from_file_location("landing_film", LANDING / "film.py")
art = module_from_spec(style)
style.loader.exec_module(art)
text = art.text
PLAYERS = (("Previous version", art.GOLD), ("Combined update", art.MINT))
TITLE = "What can you do with 12.6 seconds?"


def load():
    report = read(HERE / "results.json")
    boards = report["boards"]
    assert report["passed"] and len(boards) == 8
    assert sum(b["extra_rows"] > 0 for b in boards.values()) == 5
    assert sum(b["extra_rows"] == 0 for b in boards.values()) == 3
    cameras, cleared, sources = [], [], {}
    for role in ROLES:
        assert totals(boards, role) == report["counts"][role]
        game = boards["aj"][role]
        path = HERE / f"aj-{role}.tar.xz"
        sources[path.name] = digest(path)
        assert sources[path.name] == game["archive_sha256"] and not game["failures"]
        camera = recording(path)
        assert camera.timeline[3596] == game["ending_pile"]["final_picture"]
        ticks = []
        for event in game["clears"]:
            frame = event["frame"]
            assert event["verified"] and camera.timeline[frame] == event["after"]
            assert camera.timeline[frame - 1] == event["before"]
            ticks.extend([frame] * len(event["rows"]))
        assert len(ticks) == game["rows"]
        cameras.append(camera)
        cleared.append(ticks)
    old, new = cleared
    assert cameras[0].seed == cameras[1].seed
    assert len(set(old)) == 9 and len(old) == 12 and len(new) == 14
    assert all(cameras[0].timeline[a] == cameras[1].timeline[b] for a, b in zip(old, new))
    assert old[11] == 3513 and new[11:] == [3261, 3445, 3565]
    return report, cameras, cleared, sources


def page(label, title=None, section="PRACTICE BOARD AJ"):
    image = Image.new("RGB", art.SIZE, art.INK)
    draw = ImageDraw.Draw(image)
    text(draw, 48, 43, "SDCP    /    FALLING BLOCKS    /    " + section, 23, art.MINT)
    text(draw, 1392, 43, label, 23, art.MUTED, "rm")
    draw.line((48, 78, 1392, 78), art.RULE, 2)
    if title:
        text(draw, 46, 147, title, 58)
    return image, draw


def matching(cameras, cleared):
    shots = ((12, 78), (1, 37), (5, 32), (8, 32), (11, 32), (12, 55))
    for index, (rows, hold) in enumerate(shots):
        ticks = [times[rows - 1] for times in cleared]
        title = "After the first row" if rows == 1 else f"After {rows} rows"
        if index == 0:
            title = TITLE
        image, draw = page("MATCHED CLEARS    /    PAUSED", title)
        for x, camera, tick, player in zip((48, 732), cameras, ticks, PLAYERS):
            name, color = player
            text(draw, x, 243, name, 33, color)
            text(draw, x + 660, 238, f"{tick / 20:.2f} s", 46, art.WHITE, "rm")
            art.court(image, camera, tick, x, 295, 15, 5, 66)
        if index == 0:
            text(draw, 48, 715, "Both players cleared 12 rows. Look at the clocks.", 39)
        else:
            text(draw, 48, 714, "The boards matched after all nine clears.", 35)
            text(draw, 1392, 710, f"{(ticks[0] - ticks[1]) / 20:.1f} s earlier", 45, art.MINT, "rm")
        yield image, hold


def finish(cameras, cleared):
    # Play every second source picture. All four clears fall on odd ticks.
    holds = {3261: 35, 3445: 29, 3513: 30, 3565: 33, 3596: 49}
    for tick in [*range(3201, 3596, 2), 3596]:
        speed = "PAUSED" if tick in holds else "2× SPEED"
        if tick == 3596:
            speed = "FINAL PICTURES"
        image, draw = page(f"{speed}    /    GAME TIME    {tick / 20:.2f} s")
        for camera, times, player, x, side in zip(cameras, cleared, PLAYERS, (378, 742), (48, 1102)):
            name, color = player
            art.court(image, camera, tick, x, 124, 0, 20, 32)
            text(draw, side, 173, name, 32, color)
            text(draw, side, 286, "Rows cleared", 29, art.MUTED)
            count = bisect_right(times, tick)
            text(draw, side - 4, 394, str(count), 125, color)
            text(draw, side, 554, "Last clear", 28, art.MUTED)
            text(draw, side - 2, 621, f"{times[count - 1] / 20:.2f} s", 51)
            if tick in times:
                draw.rectangle((x - 6, 118, x + 325, 769), outline=color, width=4)
                text(draw, side, 712, "One more row", 30, color)
            if tick == 3596 and count == 14:
                text(draw, side, 712, "Two extra rows", 32, color)
        yield image, holds.get(tick, 1)


def summary(report):
    image, draw = page("THREE MINUTES PER GAME", "The update cleared more rows on five boards.",
                       "EIGHT NEW PRACTICE BOARDS")
    for x, role, (name, color) in zip((884, 1388), ROLES, PLAYERS):
        result = report["counts"][role]
        text(draw, x, 291, name, 37, color, "rm")
        text(draw, x, 410, str(result["rows"]), 96, color, "rm")
        text(draw, x, 569, str(result["placements"]), 76, art.WHITE, "rm")
    text(draw, 48, 414, "Rows cleared", 44)
    text(draw, 48, 569, "Pieces placed", 44)
    draw.line((48, 651, 1392, 651), art.RULE, 2)
    text(draw, 48, 718, "The other three boards tied on rows.", 38, art.MUTED)
    yield image, 99


def render(path):
    report, cameras, cleared, sources = load()
    path.parent.mkdir(parents=True, exist_ok=True)
    count = art.encode(path, (matching(cameras, cleared), finish(cameras, cleared), summary(report)))
    print(json.dumps(dict(
        title=TITLE, file=path.name, bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest(),
        codec="h264", width=art.SIZE[0], height=art.SIZE[1], fps=art.FPS, frames=count,
        duration_s=count / art.FPS, sources=sources, results_sha256=digest(HERE / "results.json"),
        board="aj", matched_clears=9, twelfth_row_s=[times[11] / 20 for times in cleared],
        lead_s=(cleared[0][11] - cleared[1][11]) / 20, final_rows=list(map(len, cleared)),
        eight_board_totals=report["counts"],
    ), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    if not __debug__:
        cli.error("Enable assertions to verify the recordings")
    render(cli.parse_args().path)
