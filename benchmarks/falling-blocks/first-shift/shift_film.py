"""Replay the delayed step on C and compare the three new boards."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ENTRY = HERE.parent / "entry-frame"
sys.path.insert(0, str(ENTRY))
from compare import contents, history, read
from rotations import board, normalized, poses, separated
from score import acknowledged

# Use the same fonts, court crop and clock as the first comparison.
style = spec_from_file_location("entry_film", ENTRY / "film.py")
art = module_from_spec(style)
style.loader.exec_module(art)
TARGET = 2  # Zero-based left edge of the intended placement on C.
PANELS = ((60, "combined", "Previous", art.GOLD), (670, "trial", "Revised", art.MINT))
SIDES = ("ArrowLeft", "ArrowRight")


class Camera(NamedTuple):
    files: dict
    timeline: dict
    turns: dict
    seen: dict


def camera(path, game):
    if sha256(path.read_bytes()).hexdigest() != game["archive_sha256"]:
        raise ValueError(f"Unmatched camera archive: {path.name}")
    files = contents(path)
    timeline = history(files)
    turns = {t["frame"]: t for t in map(json.loads, files["turns.jsonl"].splitlines())}
    window = {t: timeline[t] for t in range(820, 863)}
    return Camera(files, timeline, turns, poses(files, window, (848, 720)))


def matched(cameras):
    """Only show the intended target when the archived decision recurs."""
    old, new = cameras["combined"], cameras["trial"]
    reference = history(contents(HERE.parent / "early-reveal/c-combined.tar.xz"))
    return (
        all(old.timeline[t] == new.timeline[t] == reference[t] for t in range(1, 853))
        and all(old.turns[t]["params"] == new.turns[t]["params"]
                and old.turns[t]["tool"] == new.turns[t]["tool"] for t in range(4, 852, 4))
        and old.turns[848]["key"] == old.turns[852]["key"] == "ArrowLeft"
        and new.turns[852]["tool"] == "skip"
        and all(acknowledged(c.turns[t], c.turns[t + 4])
                for c in cameras.values() for t in (848, 852))
    )


def action(turn):
    if turn["tool"] == "skip":
        return "Wait"
    if turn["tool"] == "sequence":
        return "Paired drops"
    return "Press " + turn["key"].removeprefix("Arrow")


def closeup(cameras, aligned):
    title = "One column left. Press again?" if aligned else "Two runs on board C"
    pauses = {848: 27, 852: 32, 853: 22, 857: 27, 862: 15}
    for tick in range(848, 863):
        image, draw = art.page(title, "Board C    /    Slow replay", f"Frame {tick}    /    {art.clock(tick)}")
        columns = []
        for x, role, name, color in PANELS:
            cam = cameras[role]
            turn = cam.turns[tick - tick % 4]
            art.label(draw, x, 228, name, 35, color, True)
            command = "Left again" if aligned and role == "combined" and turn["frame"] == 852 else action(turn)
            art.label(draw, x + 550, 228, command, 33, art.WHITE, True, "rm")
            view = art.crop(cam.files, cam.timeline[tick]).crop((2, 2, 322, 194))
            image.paste(view.resize((550, 330)), (x, 320))
            for col in range(10):
                marked = aligned and col == TARGET
                art.label(draw, x + 27 + col * 55, 287, str(col + 1), 24,
                          art.WHITE if marked else art.SOFT, marked, "mm")
            if aligned:
                edge = x + TARGET * 55
                draw.rectangle((edge, 317, edge + 54, 652), outline=art.WHITE, width=3)
            pose = cam.seen.get(tick)
            columns.append(pose.left + 1 if pose else None)
            if pose:
                art.label(draw, x, 710, f"Left edge     /     Column {pose.left + 1}", 34, color, True)

        draw.line((60, 775, 1220, 775), "#384246", 2)
        note = "The camera records one picture every 50 milliseconds."
        if aligned:
            if tick < 852:
                note = "The white box marks the target for the left edge."
            elif tick == 852:
                note = "The game accepted Left. So far, the piece has only moved down."
            elif columns == [3, 3]:
                note = "Both pieces reached column 3 on the next picture."
            elif columns == [2, 3]:
                note = "The second Left took the previous player one column too far."
        art.label(draw, 60, 852, note, 34, art.WHITE, True)
        yield image, pauses.get(tick, 4)


def landing(cam):
    """Stop each camera at the next entry with this piece fixed in the pile."""
    original = cam.seen[852]
    last = None
    for tick in range(863, 1141):
        key = cam.timeline[tick]
        if key == last:
            continue
        last = key
        cells, ended = board(cam.files[f"pictures/{key}.jpg"], (848, 720))
        if ended:
            break
        pile = separated(cells)
        if not pile or pile == original.pile:
            continue
        piece = pile - original.pile
        if original.pile <= pile and len(piece) == 4 and normalized(piece) == original.shape:
            return tick, min(c for _, c in piece) + 1
        break
    return None


def descent(cameras, aligned):
    ends = {role: landing(cam) for role, cam in cameras.items()} if aligned else {}
    settled = bool(ends) and all(ends.values())
    finish = max(end[0] for end in ends.values()) if settled else 1032
    presses = {role: sorted(t for t, turn in cam.turns.items() if t >= 848 and turn["key"] in SIDES)
               for role, cam in cameras.items()}
    for tick in (862 + (finish - 862) * i // 64 for i in range(65)):
        title = "How many sideways presses?"
        image, draw = art.page(title, "Board C    /    From 0:42.40",
                               "Each run stops at landing" if settled else "Recorded inputs")
        for x, role, name, color in PANELS:
            cam = cameras[role]
            landed = settled and tick >= ends[role][0]
            frame = ends[role][0] if landed else tick
            art.label(draw, x, 222, name, 34, color, True)
            image.paste(art.crop(cam.files, cam.timeline[frame]), (x, 260))
            left = x + 360
            art.label(draw, left, 341, art.clock(frame), 30, art.SOFT)
            # The first command at the new entry belongs to the next piece.
            count = bisect_right(presses[role], frame - 1 if landed else frame)
            art.label(draw, left, 501, str(count), 84, color, True)
            art.label(draw, left, 581, "Left or Right", 28, art.WHITE)
            if landed:
                art.label(draw, left, 738, "Landed in", 28, art.SOFT)
                art.label(draw, left, 794, f"column {ends[role][1]}", 33, color, True)
        yield image, 28 if tick == finish else 1


def scorecard(report):
    image, draw = art.page("Rows cleared on three new boards", "External practice", "Three minutes per game")
    for x, name in ((710, "Board E"), (865, "Board F"), (1020, "Board G"), (1210, "Total")):
        art.label(draw, x, 232, name, 28, art.SOFT, True, "rm")
    players = (("selected", "Selected player", art.WHITE), ("descent", "Paired drops", art.WHITE),
               ("combined", "Paired drops + early tap", art.GOLD), ("trial", "Both + wait for a late step", art.MINT))
    for i, (role, name, color) in enumerate(players):
        y = 334 + 109 * i
        art.label(draw, 60, y, name, 35, color, True)
        values = [report["games"][case][role]["rows"] for case in "efg"]
        assert sum(values) == report["rows"][role]
        for x, value in zip((710, 865, 1020), values):
            art.label(draw, x, y, str(value), 42, art.WHITE, True, "rm")
        art.label(draw, 1210, y, str(sum(values)), 52, color, True, "rm")
    draw.line((60, 736, 1220, 736), "#384246", 2)
    delta = report["rows"]["trial"] - report["rows"]["combined"]
    change = f"{delta:+d} row" if abs(delta) == 1 else f"{delta:+d} rows"
    art.label(draw, 60, 815, f"Revised vs. previous player     /     {change}", 40, art.WHITE, True)
    status = "Practice target met" if report["passed"] else "Practice target missed"
    art.label(draw, 60, 898, "Board C was the replay. Only E, F and G count here.", 28, art.SOFT)
    art.label(draw, 1210, 898, status, 28, art.WHITE, True, "rm")
    yield image, 68


def scenes(report):
    cameras = {role: camera(HERE / f"c-{role}.tar.xz", report["games"]["c"][role])
               for role in ("combined", "trial")}
    aligned = matched(cameras)
    yield from closeup(cameras, aligned)
    yield from descent(cameras, aligned)
    yield from scorecard(report)


def render(path):
    report = read(HERE / "results.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x960",
           "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
           "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    count = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for image, duration in scenes(report):
            raw = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(raw)
            count += duration
    if encoder.returncode:
        raise RuntimeError("Could not encode replay")
    print(count, count / 10, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    render(parser.parse_args().path)
