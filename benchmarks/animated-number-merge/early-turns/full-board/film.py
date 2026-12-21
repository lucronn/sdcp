"""Play equal game-clock pictures, slowing to real time when a terminal caption appears."""

import argparse
import json
import sys
from pathlib import Path

from PIL import ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from movie import DIM, canvas, font, selected_images, video_writer


def stamp(seconds):
    return f"{int(seconds) // 60}:{seconds % 60:05.2f}"


def render(recovery, early, output):
    result = json.loads((HERE / "comparison.json").read_bytes())
    refs = {
        role: json.loads((HERE / role / "pictured.json").read_bytes())
        for role in ("recovery", "early")
    }
    start = max(d["first_frame"] for d in refs.values())
    stop = min(d["last_frame"] for d in refs.values())
    common = set(range(start, stop + 1))
    for d in refs.values():
        common.difference_update(d["absent_camera_frames"])
    assert start in common and stop in common
    events = sorted(
        {x["frame"] for d in refs.values() for x in d["first_messages"].values()}
    )
    closeups = {f for node in events for f in range(node - 36, node + 23)} & common
    both_done = all(d["first_messages"] for d in refs.values())
    lead_end = min(stop, max(events) + 50) if both_done else stop
    first = result["first_different_control"]
    pivot = first["frame"] if first and first["identical_picture"] else None
    samples = sorted(
        (
            {f for f in common if f <= lead_end and (f - start) % 24 == 0}
            | closeups
            | {7196, stop, pivot}
        )
        & common
    )
    opening = canvas(
        "Can the player finish 2048?",
        "Both start on the same board. Each gets twelve minutes with the original animations.",
        "Wait for the grid",
        "Early-arrow trial",
    )
    check = canvas(
        "Six minutes in",
        "The game prints both scores. Each arrow comes from the same planner.",
        f"Grid player   {result['recovery']['six_minute_score']:,} points"
        if result["recovery"]["six_minute_score"] is not None
        else "Grid player",
        f"Early trial   {result['early']['six_minute_score']:,} points"
        if result["early"]["six_minute_score"] is not None
        else "Early trial",
    )

    def outcome(role):
        r = result[role]
        name = "Grid player" if role == "recovery" else "Early trial"
        for kind, word in (("win", "won"), ("loss", "lost")):
            if kind in r["first_messages"]:
                clock = result.get("win_comparison_clock") or "first_messages"
                return f"{name}   {word} at {stamp(r[clock][kind])}"
        return f"{name}   {r['score']:,} points" if r["score"] is not None else name

    finish = canvas(
        "The game at twelve minutes",
        "Original pictures from the final observation of each run.",
        outcome("recovery"),
        outcome("early"),
    )
    turning = canvas(
        "The finish in real time",
        "Watch the board and the game's own message.",
        "Grid player",
        "Early-arrow trial",
    )
    if pivot is not None:

        def action(pair):
            return (
                "waits"
                if pair[0] == "skip"
                else "presses " + pair[1]["key"].removeprefix("Arrow")
            )

        different = canvas(
            "The first different move",
            "Two copies of the same picture, from the same instant in each game.",
            "Grid player   " + action(first["left"]),
            "Early trial   " + action(first["right"]),
        )
    shots = [
        selected_images(file, set(samples) | {start}, decisions_only=False)
        for file in (recovery, early)
    ]
    sequence = [(start, opening, "Opening board")] * 25
    for f in samples:
        scene = turning if f in closeups else opening
        annotation = "Real time" if f in closeups else "24× game time"
        if f == 7196:
            sequence.extend([(f, check, "Six-minute checkpoint")] * 44)
        if f == pivot:
            sequence.extend([(f, different, "First different control")] * 48)
        if f == stop:
            sequence.extend([(f, finish, "Last recorded picture")] * 76)
        else:
            sequence.append((f, scene, annotation))
    with video_writer(output) as stream:
        for f, scene, annotation in sequence:
            page = scene.copy()
            page.paste(shots[0][f], (141, 166))
            page.paste(shots[1][f], (760, 166))
            ImageDraw.Draw(page).text(
                (640, 687),
                f"{stamp(f / 20)}   •   {annotation}",
                font=font(19),
                fill=DIM,
                anchor="mm",
            )
            stream.write(page.tobytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("recovery", "early", "output"):
        p.add_argument(arg, type=Path)
    render(**vars(p.parse_args()))
