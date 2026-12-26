"""Show the two native daily comparisons at matching game times from the archived JPEGs."""

import argparse
from bisect import bisect_left
from pathlib import Path
import subprocess
import sys

from native import DAYS, HERE, TEN_MINUTES, read

sys.path.insert(0, str(TEN_MINUTES))
from audit import ledger
from film import DIM, font, panel, sampled, scene, stamp, view

SIDES = (("parent", "Selected download", "#a9c7ff"), ("trial", "Revised maze player", "#84e0ae"))


def board(day, folder):
    rows = [ledger(folder / role) for role, _, _ in SIDES]
    common = sorted({r["frame"] for r in rows[0]} & {r["frame"] for r in rows[1]})
    if not common:
        raise ValueError("The two cameras share no game frame")
    wanted = {common[bisect_left(common, n)] for n in range(common[0], common[-1] + 1, 16)}
    wanted.add(common[-1])
    samples = [
        sampled(folder / role, log, wanted) for (role, _, _), log in zip(SIDES, rows, strict=True)
    ]
    for left, right in zip(*samples, strict=True):
        assert left[0]["frame"] == right[0]["frame"]
        image, draw = scene("Two notebooks, one maze", f"{DAYS[day][0]}   ·   Ubuntu organizer practice")
        for i, ((_, label, color), (row, jpeg, peak)) in enumerate(
            zip(SIDES, (left, right), strict=True)
        ):
            hud = row.get("hud")
            caption = (
                f"Floor {hud['floor']}   ×   {hud['nutrients']} nutrients" if hud else "Opening screen"
            )
            panel(
                image,
                draw,
                i,
                label,
                color,
                view(jpeg, row.get("maze_tiles")),
                caption,
                f"Best score   {peak}",
            )
        draw.text(
            (47, 675),
            f"Game clock   {stamp(left[0]['seconds'])}     ·     8× playback     ·     Crops follow the players",
            font=font(22),
            fill=DIM,
        )
        yield image.tobytes()
    image, draw = scene(
        "Highest score on this board", f"{DAYS[day][0]}   ·   Original picture at each player's peak"
    )
    peaks = []
    for i, ((role, label, color), log) in enumerate(zip(SIDES, rows, strict=True)):
        side = folder / role
        result = read(side / "audit.json")
        peak = result["pictured_peak"]
        peaks.append(peak)
        row = next(r for r in log if r["frame"] == peak["frame"])
        panel(
            image,
            draw,
            i,
            label,
            color,
            view((side / result["peak_image"]).read_bytes(), row.get("maze_tiles")),
            f"{stamp(peak['seconds'])}   ·   {result['delivered']}/599 decisions",
            f"{peak['score']} points",
        )
    old, new = peaks
    caption = "Blarglike   ·   Two minutes per notebook   ·   Scores read from the game screen"
    if old["sha256"] == new["sha256"] and old["frame"] != new["frame"]:
        faster = "Revised player" if new["frame"] < old["frame"] else "Selected download"
        caption = f"Identical peak picture   ·   {faster} reached it {abs(old['seconds'] - new['seconds']):.1f} s sooner"
    draw.text((47, 675), caption, font=font(22), fill=DIM)
    yield from [image.tobytes()] * 30


def detour(folder):
    proof = read(HERE / "floor-detour.json")
    evidence = []
    for role, _, _ in SIDES:
        branch = proof["players"][role]["branch"]
        first = branch[0]["frame"]
        samples = list(sampled(folder / role, ledger(folder / role), set(range(first, first + 41, 4))))
        assert len(samples) == 11 and samples[0][0]["image_sha256"] == branch[0]["jpeg"]
        evidence.append(samples)
    for left, right in zip(*evidence, strict=True):
        image, draw = scene(
            "One step from the exit",
            "Floor 14   ·   Each replay starts on the same picture, at its own game time",
        )
        for i, ((_, label, color), (row, jpeg, _)) in enumerate(zip(SIDES, (left, right), strict=True)):
            hud = row["hud"]
            action = row["key"].removeprefix("Arrow") if row["key"] else "Wait"
            panel(
                image,
                draw,
                i,
                label,
                color,
                view(jpeg, row["maze_tiles"]),
                f"{stamp(row['seconds'])}   ·   Floor {hud['floor']}   ·   {hud['nutrients']} nutrients",
                f"Input   {action}",
            )
        draw.text(
            (47, 675),
            "The selected player takes the exit. The revised player goes left twice and comes back.",
            font=font(22),
            fill=DIM,
        )
        yield from [image.tobytes()] * 5
    draw.rectangle((42, 660, 1240, 718), fill="#101820")
    draw.text(
        (47, 675),
        "Four extra moves cost 1.6 game seconds. Both end the board with 390 points.",
        font=font(22),
        fill=DIM,
    )
    yield from [image.tobytes()] * 25


def render(runs, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for day in DAYS:
            for data in board(day, runs / day):
                encoder.stdin.write(data)
        for data in detour(runs / "oct19"):
            encoder.stdin.write(data)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the native comparison")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "runs", type=Path, help="Day/role folders with extracted receipts and decisions.zst"
    )
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.runs, args.output)
