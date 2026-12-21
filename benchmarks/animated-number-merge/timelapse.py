"""Play both six-minute games at 24× using their timestamped gateway pictures."""

import argparse
import json
from pathlib import Path

from PIL import ImageDraw

from movie import DIM, canvas, font, selected_images, video_writer


def render(study, control, recovery, output):
    result = json.loads((study / "comparison.json").read_bytes())
    times = list(range(4, 7197, 24))
    final_frame = 7196
    first_choice = result["first_different_live_control"]
    pivot = (
        first_choice["frame"] if first_choice and first_choice["same_picture"] else None
    )
    frames = [times[0]] * 30 + times + [final_frame] * 70
    if pivot is not None:
        at = next(i for i, t in enumerate(frames) if t >= pivot)
        frames[at:at] = [pivot] * 60
    required = set(frames)
    left = selected_images(control, required, decisions_only=True)
    right = selected_images(recovery, required, decisions_only=True)
    live = canvas(
        "2048 on a second starting board",
        "Six minutes at 24×. Each pair of pictures comes from the same point on the contest clock.",
        "Installed player",
        "Grid recovery",
    )
    moment = None
    if pivot is not None:

        def label(role):
            tool, params = first_choice[role]
            return (
                "waits"
                if tool == "skip"
                else "presses " + params["key"].removeprefix("Arrow")
            )

        moment = canvas(
            "The first different move",
            "Both saw this picture. The repair checked all 16 squares against two consecutive images.",
            "Installed   " + label("installed"),
            "Grid recovery   " + label("recovery"),
        )
    subtitle = "Each player had six minutes. These are the game's own counters."
    if result["recovery"]["score_evidence"] != "two printed counters":
        subtitle = "The repair's bonus covers SCORE. The last clear score plus the merge matches BEST."
    finish = canvas(
        "The final scores",
        subtitle,
        f"Installed   {result['installed']['score']:,} points",
        f"Grid recovery   {result['recovery']['score']:,} points",
    )
    with video_writer(output) as stream:
        for tick in frames:
            scene = moment if tick == pivot else finish if tick == final_frame else live
            page = scene.copy()
            page.paste(left[tick], (141, 166))
            page.paste(right[tick], (760, 166))
            seconds = tick / 20
            clock = f"{int(seconds) // 60}:{seconds % 60:04.1f} game time"
            ImageDraw.Draw(page).text(
                (640, 687), clock, font=font(19), fill=DIM, anchor="mm"
            )
            stream.write(page.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("study", "control", "recovery", "output"):
        parser.add_argument(name, type=Path)
    render(**vars(parser.parse_args()))
